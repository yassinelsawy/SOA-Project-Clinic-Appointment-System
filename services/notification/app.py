"""MediBook-20 Notification Service (port 5005).

Owns table: notification_log.
Calls (Phase 2): Appointment, Patient, Doctor & Schedule, and Billing services.
"""

from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request

from config import Config

app = Flask(__name__)

VALID_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")
TWO_PLACES = Decimal("0.01")


# ---------------------------------------------------------------------------
# Errors and helpers
# ---------------------------------------------------------------------------

class ServiceError(Exception):
    """Application error serialized into the standard JSON error envelope."""

    def __init__(self, status, code, message):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_response(status, code, message):
    """Build the unified MediBook error JSON response."""
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(ServiceError)
def handle_service_error(err):
    return error_response(err.status, err.code, err.message)


@app.errorhandler(mysql.connector.Error)
def handle_db_error(_err):
    return error_response(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")


@app.errorhandler(400)
def handle_400(_err):
    return error_response(400, "BAD_REQUEST", "Bad request")


@app.errorhandler(404)
def handle_404(_err):
    return error_response(404, "NOT_FOUND", "Resource not found")


@app.errorhandler(405)
def handle_405(_err):
    return error_response(405, "METHOD_NOT_ALLOWED", "Method not allowed")


@app.errorhandler(500)
def handle_500(_err):
    return error_response(500, "INTERNAL_ERROR", "Internal server error")


def get_db():
    """Open a MySQL connection or raise 503 if the database is unavailable."""
    try:
        return mysql.connector.connect(**Config.DB_CONFIG)
    except mysql.connector.Error:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")


def call_service(service_key, path):
    """GET a downstream service with timeout=3, raising 503 if unreachable or invalid."""
    base_url = Config.SERVICES[service_key]
    unavailable = ServiceError(
        503,
        "SERVICE_UNAVAILABLE",
        f"{service_key.capitalize()} service is temporarily unavailable",
    )
    try:
        resp = requests.get(f"{base_url}{path}", timeout=Config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        raise unavailable
    try:
        body = resp.json()
    except ValueError:
        raise unavailable
    return resp.status_code, body


def is_positive_int(value):
    """Return True only for strict positive integers (excluding booleans)."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def format_money(amount):
    """Format a numeric amount to 2 decimal places using half-up rounding."""
    try:
        dec = Decimal(str(amount)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except Exception:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Billing service returned an invalid total")
    return f"{dec:.2f}"


def parse_send_body():
    """Validate JSON body for POST /api/notifications/send."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ServiceError(400, "VALIDATION_ERROR", "Request body must be a JSON object")

    appointment_id = data.get("appointment_id")
    if not is_positive_int(appointment_id):
        raise ServiceError(400, "VALIDATION_ERROR", "'appointment_id' must be a positive integer")

    raw_type = data.get("type")
    if not isinstance(raw_type, str) or not raw_type.strip():
        raise ServiceError(400, "VALIDATION_ERROR", "'type' is required")

    notif_type = raw_type.strip().upper()
    if notif_type not in VALID_TYPES:
        raise ServiceError(
            400,
            "VALIDATION_ERROR",
            f"'type' must be one of: {', '.join(VALID_TYPES)}",
        )
    return appointment_id, notif_type


def parse_patient_id_param():
    """Validate required positive-integer patient_id query parameter."""
    raw = request.args.get("patient_id")
    if raw is None or not raw.strip():
        raise ServiceError(400, "VALIDATION_ERROR", "Query parameter 'patient_id' is required")
    try:
        patient_id = int(raw.strip())
    except ValueError:
        raise ServiceError(400, "VALIDATION_ERROR", "'patient_id' must be a positive integer")
    if patient_id <= 0:
        raise ServiceError(400, "VALIDATION_ERROR", "'patient_id' must be a positive integer")
    return patient_id


def fetch_resource(service_key, path, label):
    """Fetch a JSON object from a downstream service, mapping 404 and 503 cleanly."""
    status, body = call_service(service_key, path)
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"{label} not found")
    if status != 200 or not isinstance(body, dict):
        raise ServiceError(
            503,
            "SERVICE_UNAVAILABLE",
            f"{service_key.capitalize()} service is temporarily unavailable",
        )
    return body


def extract_appointment_ids(appt):
    """Extract and validate patient_id, doctor_id, slot_id from an appointment payload."""
    patient_id = appt.get("patient_id")
    doctor_id = appt.get("doctor_id")
    slot_id = appt.get("slot_id")

    if doctor_id is None and isinstance(appt.get("doctor"), dict):
        doctor_id = appt["doctor"].get("doctor_id")
    if slot_id is None and isinstance(appt.get("slot"), dict):
        slot_id = appt["slot"].get("slot_id")

    if not all(is_positive_int(x) for x in (patient_id, doctor_id, slot_id)):
        raise ServiceError(
            503,
            "SERVICE_UNAVAILABLE",
            "Appointment service returned an unexpected response",
        )
    return patient_id, doctor_id, slot_id


def build_messages(notif_type, appointment_id, patient, doctor, slot, total_str=None):
    """Build formatted EMAIL and SMS message strings for console output and logging."""
    clinic = Config.CLINIC_NAME
    patient_name = patient.get("name", "Patient")
    email = patient.get("email", "")
    phone = patient.get("phone", "")
    doctor_name = doctor.get("name", "Doctor")
    room = doctor.get("room") or "TBD"
    slot_date = slot.get("slot_date", "")
    slot_time = slot.get("start_time", "")

    templates = {
        "CONFIRMED": (
            f"Appointment #{appointment_id} confirmed",
            f"Dear {patient_name}, your appointment with {doctor_name} is on "
            f"{slot_date} at {slot_time}, room {room}. Amount due: {total_str} EGP.",
            f"Appt #{appointment_id} confirmed {slot_date} {slot_time}. Pay {total_str} EGP.",
        ),
        "CANCELLED": (
            f"Appointment #{appointment_id} cancelled",
            f"Dear {patient_name}, your appointment with {doctor_name} on "
            f"{slot_date} at {slot_time}, room {room}, has been cancelled.",
            f"Appt #{appointment_id} cancelled ({slot_date} {slot_time}).",
        ),
        "COMPLETED": (
            f"Appointment #{appointment_id} completed",
            f"Dear {patient_name}, your visit with {doctor_name} on "
            f"{slot_date} at {slot_time}, room {room}, is completed. Thank you for choosing {clinic}.",
            f"Appt #{appointment_id} completed. Thank you for visiting {clinic}.",
        ),
        "RESCHEDULED": (
            f"Appointment #{appointment_id} rescheduled",
            f"Dear {patient_name}, your appointment with {doctor_name} has been rescheduled to "
            f"{slot_date} at {slot_time}, room {room}.",
            f"Appt #{appointment_id} rescheduled to {slot_date} {slot_time}, room {room}.",
        ),
    }

    subject, body, sms_body = templates[notif_type]
    email_msg = f"EMAIL TO: {email}\nSubject: [{clinic}] {subject}\nBody: {body}"
    sms_msg = f"SMS TO: {phone} | {clinic}: {sms_body}"
    return email_msg, sms_msg


def log_notifications(appointment_id, patient_id, notif_type, email_msg, sms_msg):
    """Insert EMAIL and SMS rows into notification_log in one transaction."""
    conn = get_db()
    cursor = conn.cursor()
    try:
        sql = (
            "INSERT INTO notification_log "
            "(appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)"
        )
        cursor.execute(sql, (appointment_id, patient_id, "EMAIL", notif_type, email_msg))
        cursor.execute(sql, (appointment_id, patient_id, "SMS", notif_type, sms_msg))
        conn.commit()
    except mysql.connector.Error:
        conn.rollback()
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")
    finally:
        cursor.close()
        conn.close()


def notification_to_json(row):
    """Serialize a notification_log database row to JSON-safe dict."""
    sent_at = row.get("sent_at")
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": sent_at.isoformat(sep=" ") if sent_at is not None else None,
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    """Health check endpoint."""
    return jsonify({"service": Config.SERVICE_NAME, "status": "UP"}), 200


@app.post("/api/notifications/send")
def send_notification():
    """Compose, log, and print EMAIL + SMS notifications for an appointment."""
    appointment_id, notif_type = parse_send_body()

    appt = fetch_resource("appointment", f"/api/appointments/{appointment_id}", f"Appointment {appointment_id}")
    patient_id, doctor_id, slot_id = extract_appointment_ids(appt)

    patient = fetch_resource("patient", f"/api/patients/{patient_id}", f"Patient {patient_id}")
    doctor = fetch_resource("doctor", f"/api/doctors/{doctor_id}", f"Doctor {doctor_id}")
    slot = fetch_resource("doctor", f"/api/slots/{slot_id}", f"Slot {slot_id}")

    total_str = None
    if notif_type == "CONFIRMED":
        invoice = fetch_resource(
            "billing",
            f"/api/billing/invoices/{appointment_id}",
            f"Invoice for appointment {appointment_id}",
        )
        total_str = format_money(invoice.get("total"))

    email_msg, sms_msg = build_messages(
        notif_type, appointment_id, patient, doctor, slot, total_str
    )
    # Persist before printing so a DB outage returns 503 without claiming delivery
    log_notifications(appointment_id, patient_id, notif_type, email_msg, sms_msg)

    print(email_msg, flush=True)
    print(sms_msg, flush=True)

    return jsonify({"logged": 2}), 201


@app.get("/api/notifications")
def get_notifications():
    """Return a patient's logged notifications, newest first."""
    patient_id = parse_patient_id_param()

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at "
            "FROM notification_log "
            "WHERE patient_id = %s "
            "ORDER BY sent_at DESC, notification_id DESC",
            (patient_id,),
        )
        rows = cursor.fetchall()
    except mysql.connector.Error:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")
    finally:
        cursor.close()
        conn.close()

    return jsonify([notification_to_json(row) for row in rows]), 200


if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
