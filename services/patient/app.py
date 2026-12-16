import re
from urllib.parse import quote

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

import config

app = Flask(__name__)

# Some helpers

class ServiceUnavailable(Exception):
    """Raised by call_service when another service is down or too slow."""


def error(code, message, status):
    # unified error format
    return jsonify({"error": {"code": code, "message": message}}), status


def get_db():
    return mysql.connector.connect(**config.DB_CONFIG)


def call_service(method, service, path, json_body=None, params=None):
    url = config.SERVICES[service] + path
    try:
        response = requests.request(method, url, json=json_body, params=params,
                                    timeout=config.REQUEST_TIMEOUT)
    except requests.RequestException:
        # Base class of every requests error (connection refused, timeout, broken
        # response...), so any failure to reach the other service is a clean 503
        raise ServiceUnavailable(f"The {service} service is unavailable")
    try:
        body = response.json()
    except ValueError:  # the other service answered with something that is not JSON
        body = None
    return response.status_code, body


# ---------------------------------------------------------------------------
# Patient helpers
# ---------------------------------------------------------------------------

def to_profile(row):
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": row["completed_visits"],
    }


def load_patient(patient_id):
    # Returns the patient row (without password_hash), or None if the id does not exist
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def validate_register(data):
    # Returns an error message for the first rule that fails, or None if everything is valid
    name = data.get("name")
    email = data.get("email")
    phone = data.get("phone")
    password = data.get("password")
    plan = data.get("insurance_plan_code")

    # Types are checked first so that .strip() / len() can never crash with a 500
    if not isinstance(name, str) or not name.strip():
        return "name is required"
    if len(name.strip()) > 100:
        return "name must be at most 100 characters"
    if not isinstance(email, str) or "@" not in email:
        return "email must contain @"
    if len(email.strip()) > 100:
        return "email must be at most 100 characters"
    # [0-9] instead of \d: \d would also accept non-ASCII digits such as Arabic-Indic ones
    if not isinstance(phone, str) or not re.fullmatch(r"01[0-9]{9}", phone):
        return "phone must be 11 digits starting with 01"
    if not isinstance(password, str) or len(password) < 6:
        return "password must be at least 6 characters"
    if plan is not None and not isinstance(plan, str):
        return "insurance_plan_code must be a string"
    return None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

# Ground rule 4: health check
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"}), 200


# Spec 5.2: POST /api/patients/register
@app.route("/api/patients/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    message = validate_register(data)
    if message:
        return error("VALIDATION_ERROR", message, 400)

    name = data["name"].strip()
    email = data["email"].strip()
    phone = data["phone"]
    password = data["password"]
    plan = data.get("insurance_plan_code")
    if plan is not None:
        plan = plan.strip().upper()
    if not plan:  # missing, null or "" all mean "no insurance" -> stored as NULL
        plan = None

    # Ground rule 1: the plan is checked through the Billing API, never its table
    if plan is not None:
        status, _ = call_service("GET", "billing", "/api/billing/plans/" + quote(plan, safe=""))
        if status == 404:
            return error("VALIDATION_ERROR", "Unknown insurance plan", 400)
        if status != 200:
            return error("SERVICE_UNAVAILABLE", "The billing service could not check the plan", 503)

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT patient_id FROM patients WHERE email = %s", (email,))
        if cursor.fetchone():
            return error("EMAIL_EXISTS", "This email is already registered", 409)

        try:
            cursor.execute(
                "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
                "VALUES (%s, %s, %s, %s, %s)",
                (name, email, phone, generate_password_hash(password), plan),
            )
        except mysql.connector.IntegrityError as e:
            # 1062 = duplicate key: another request registered the same email
            # between our SELECT and this INSERT (the UNIQUE column catches it)
            if e.errno == 1062:
                return error("EMAIL_EXISTS", "This email is already registered", 409)
            raise
        conn.commit()
        new_id = cursor.lastrowid
    finally:
        cursor.close()
        conn.close()

    return jsonify(to_profile(load_patient(new_id))), 201


# Spec 5.2: POST /api/patients/login
@app.route("/api/patients/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("VALIDATION_ERROR", "Request body must be a JSON object", 400)

    email = data.get("email")
    password = data.get("password")
    if not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password:
        return error("VALIDATION_ERROR", "email and password are required", 400)

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
            (email.strip(),),
        )
        row = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    # Same 401 and same message for unknown email and wrong password,
    # so nobody can use login to find out which emails are registered
    if row is None or not check_password_hash(row["password_hash"], password):
        return error("INVALID_CREDENTIALS", "Wrong email or password", 401)

    return jsonify({"patient_id": row["patient_id"], "name": row["name"]}), 200


# Spec 5.2: GET /api/patients/{patient_id}
@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    row = load_patient(patient_id)
    if row is None:
        return error("NOT_FOUND", f"Patient {patient_id} not found", 404)
    return jsonify(to_profile(row)), 200


# Spec 5.2 + 6.3 step 3: PUT /api/patients/{patient_id}/visits (called by Appointment)
@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def add_visit(patient_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        # One statement: the database adds 1 itself, so two calls at once both count
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 WHERE patient_id = %s",
            (patient_id,),
        )
        # rowcount = rows changed; 0 means no patient has this id
        if cursor.rowcount == 0:
            return error("NOT_FOUND", f"Patient {patient_id} not found", 404)
        conn.commit()
    finally:
        cursor.close()
        conn.close()

    return jsonify(to_profile(load_patient(patient_id))), 200


# Phase 3 (task 3.3): GET /api/patients/{patient_id}/appointments
# Profile from our own table + the list from the Appointment Service (never its table)
@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def get_patient_appointments(patient_id):
    row = load_patient(patient_id)
    if row is None:
        return error("NOT_FOUND", f"Patient {patient_id} not found", 404)

    # If Appointment is down, call_service raises ServiceUnavailable -> clean 503
    status, body = call_service("GET", "appointment", "/api/appointments",
                                params={"patient_id": patient_id})
    if status != 200 or not isinstance(body, list):
        return error("SERVICE_UNAVAILABLE", "The appointment service could not return the list", 503)

    return jsonify({"patient": to_profile(row), "appointments": body}), 200


# ---------------------------------------------------------------------------
# Error handlers: every error is JSON, never an HTML page (ground rules 3 and 5)
# ---------------------------------------------------------------------------

@app.errorhandler(ServiceUnavailable)
def handle_service_unavailable(e):
    return error("SERVICE_UNAVAILABLE", str(e), 503)


@app.errorhandler(mysql.connector.Error)
def handle_db_error(e):
    return error("SERVICE_UNAVAILABLE", "The Patient database is temporarily unavailable", 503)


@app.errorhandler(404)
def handle_404(e):
    return error("NOT_FOUND", "The requested URL was not found", 404)


@app.errorhandler(405)
def handle_405(e):
    return error("METHOD_NOT_ALLOWED", "This method is not allowed for this URL", 405)


@app.errorhandler(500)
def handle_500(e):
    return error("INTERNAL_ERROR", "An unexpected error occurred", 500)


if __name__ == "__main__":
    app.run(port=config.PORT)
