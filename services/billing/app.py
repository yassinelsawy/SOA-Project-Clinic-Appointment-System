"""MediBook-20 Billing Service (port 5003).

Owns tables: insurance_plans, invoices.
Calls: Doctor & Schedule Service (consultation fee), Patient Service (plan + visits).
"""
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request

from config import Config

app = Flask(__name__)

TWO_PLACES = Decimal("0.01")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class ServiceError(Exception):
    """Raised by helpers; turned into the standard error JSON by the handler below."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error(status, code, message):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(ServiceError)
def handle_service_error(e):
    return error(e.status, e.code, e.message)


@app.errorhandler(404)
def handle_404(_e):
    return error(404, "NOT_FOUND", "Resource not found")


@app.errorhandler(405)
def handle_405(_e):
    return error(405, "METHOD_NOT_ALLOWED", "Method not allowed")


@app.errorhandler(500)
def handle_500(_e):
    return error(500, "INTERNAL_ERROR", "Internal server error")


def get_db():
    try:
        return mysql.connector.connect(**Config.DB_CONFIG)
    except mysql.connector.Error:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")


def money(value):
    """Round a Decimal to 2 places (half up)."""
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def call_service(base_url, path, service_name):
    """GET another service. Returns (status_code, json_body). Raises 503 if it is down."""
    unavailable = ServiceError(503, "SERVICE_UNAVAILABLE",
                               f"{service_name} service is temporarily unavailable")
    try:
        resp = requests.get(f"{base_url}{path}", timeout=Config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        raise unavailable
    try:
        body = resp.json()
    except ValueError:
        # The other service answered with something that is not JSON
        raise unavailable
    return resp.status_code, body


def is_positive_int(value):
    # bool is a subclass of int in Python, so True would count as 1 without this check
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def get_json_body(*required):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ServiceError(400, "VALIDATION_ERROR", "Request body must be JSON")
    missing = [f for f in required if data.get(f) in (None, "")]
    if missing:
        raise ServiceError(400, "VALIDATION_ERROR", f"Missing required fields: {', '.join(missing)}")
    for f in required:
        if not is_positive_int(data[f]):
            raise ServiceError(400, "VALIDATION_ERROR", f"'{f}' must be a positive integer")
    return data


# ---------------------------------------------------------------------------
# Data access
# ---------------------------------------------------------------------------

def fetch_plan(plan_code):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code = %s",
            (plan_code,),
        )
        return cur.fetchone()
    finally:
        conn.close()


def plan_to_json(plan):
    return {
        "plan_code": plan["plan_code"],
        "plan_name": plan["plan_name"],
        "coverage_percent": float(plan["coverage_percent"]),
        "max_coverage": float(plan["max_coverage"]),
    }


def fetch_doctor_fee(doctor_id):
    status, body = call_service(Config.DOCTOR_SERVICE_URL, f"/api/doctors/{doctor_id}", "Doctor")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")
    return Decimal(str(body["consultation_fee"]))


def fetch_patient(patient_id):
    status, body = call_service(Config.PATIENT_SERVICE_URL, f"/api/patients/{patient_id}", "Patient")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Patient {patient_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Patient service is temporarily unavailable")
    return body


def invoice_to_json(row):
    out = dict(row)
    for key in ("consultation_fee", "loyalty_discount", "insurance_covered", "booking_fee", "total"):
        out[key] = float(out[key])
    if out.get("created_at") is not None:
        out["created_at"] = out["created_at"].isoformat(sep=" ")
    return out


# ---------------------------------------------------------------------------
# The 6-step calculation (pure function, no Flask / DB)
# ---------------------------------------------------------------------------

def calculate_price(consultation_fee, completed_visits, plan):
    """
    1. fee = the doctor's consultation_fee
    2. loyalty_discount = 10% of fee if completed_visits >= LOYALTY_THRESHOLD, otherwise 0
    3. after_discount = fee - loyalty_discount
    4. insurance_covered = after_discount * coverage_percent / 100, capped at max_coverage
       (0 if the patient has no plan)
    5. booking_fee = 20 + T (never covered by insurance)
    6. total = after_discount - insurance_covered + booking_fee
    All amounts are Decimal, rounded to 2 decimals.
    """
    fee = money(consultation_fee)

    if completed_visits >= Config.LOYALTY_THRESHOLD:
        loyalty_discount = money(fee * Config.LOYALTY_DISCOUNT)
    else:
        loyalty_discount = money(0)
    after_discount = fee - loyalty_discount

    if plan:
        percent = Decimal(str(plan["coverage_percent"])) / Decimal(100)
        cap = Decimal(str(plan["max_coverage"]))
        insurance_covered = money(min(after_discount * percent, cap))
    else:
        insurance_covered = money(0)

    booking_fee = money(Config.BOOKING_FEE)
    total = money(after_discount - insurance_covered + booking_fee)

    return {
        "consultation_fee": fee,
        "loyalty_discount": loyalty_discount,
        "insurance_plan": plan["plan_code"] if plan else None,
        "insurance_covered": insurance_covered,
        "booking_fee": booking_fee,
        "total": total,
    }


def build_quote(patient_id, doctor_id):
    """Gather the inputs from the Doctor and Patient services, then calculate."""
    fee = fetch_doctor_fee(doctor_id)
    patient = fetch_patient(patient_id)

    plan = None
    plan_code = patient.get("insurance_plan_code")
    if plan_code:
        plan = fetch_plan(plan_code)

    visits = int(patient.get("completed_visits") or 0)
    return calculate_price(fee, visits, plan)


def quote_to_json(patient_id, doctor_id, q):
    out = {"patient_id": patient_id, "doctor_id": doctor_id}
    out.update({k: (float(v) if isinstance(v, Decimal) else v) for k, v in q.items()})
    return out


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return jsonify({"service": "billing", "status": "UP"})


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    plan = fetch_plan(plan_code)
    if plan is None:
        return error(404, "NOT_FOUND", f"Insurance plan '{plan_code}' not found")
    return jsonify(plan_to_json(plan))


@app.post("/api/billing/quote")
def quote():
    data = get_json_body("patient_id", "doctor_id")
    q = build_quote(data["patient_id"], data["doctor_id"])
    return jsonify(quote_to_json(data["patient_id"], data["doctor_id"], q))


@app.post("/api/billing/invoices")
def create_invoice():
    data = get_json_body("appointment_id", "patient_id", "doctor_id")
    appointment_id = data["appointment_id"]

    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT invoice_id FROM invoices WHERE appointment_id = %s", (appointment_id,))
        if cur.fetchone():
            return error(409, "INVOICE_EXISTS",
                         f"Appointment {appointment_id} already has an invoice")

        q = build_quote(data["patient_id"], data["doctor_id"])

        try:
            cur.execute(
                "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, "
                "loyalty_discount, insurance_covered, booking_fee, total, status) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, 'ISSUED')",
                (appointment_id, data["patient_id"], q["consultation_fee"],
                 q["loyalty_discount"], q["insurance_covered"], q["booking_fee"], q["total"]),
            )
            conn.commit()
        except mysql.connector.IntegrityError:
            # Another request created it between our check and the insert
            conn.rollback()
            return error(409, "INVOICE_EXISTS",
                         f"Appointment {appointment_id} already has an invoice")

        # Return the saved row, so this answer has the same shape as GET /invoices/{id}
        cur.execute("SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,))
        result = invoice_to_json(cur.fetchone())
        result["insurance_plan"] = q["insurance_plan"]
        return jsonify(result), 201
    finally:
        conn.close()


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,))
        row = cur.fetchone()
    finally:
        conn.close()
    if row is None:
        return error(404, "NOT_FOUND", f"No invoice for appointment {appointment_id}")
    return jsonify(invoice_to_json(row))


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT status FROM invoices WHERE appointment_id = %s", (appointment_id,))
        row = cur.fetchone()
        if row is None:
            return error(404, "NOT_FOUND", f"No invoice for appointment {appointment_id}")
        if row["status"] == "CANCELLED":
            return error(409, "INVALID_STATUS",
                         f"Invoice for appointment {appointment_id} is already cancelled")

        cur.execute(
            "UPDATE invoices SET status = 'CANCELLED' "
            "WHERE appointment_id = %s AND status <> 'CANCELLED'",
            (appointment_id,),
        )
        conn.commit()
        if cur.rowcount == 0:
            return error(409, "INVALID_STATUS",
                         f"Invoice for appointment {appointment_id} is already cancelled")

        cur.execute("SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,))
        return jsonify(invoice_to_json(cur.fetchone()))
    finally:
        conn.close()


if __name__ == "__main__":
    app.run(port=Config.PORT, debug=Config.DEBUG)
