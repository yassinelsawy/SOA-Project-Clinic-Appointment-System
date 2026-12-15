
import re
from datetime import datetime

import mysql.connector
import requests
from flask import Flask, jsonify, request

from config import Config

app = Flask(__name__)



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


def call_service(method, service_key, path, json_body=None):
    """Call another service with timeout=3. Returns (status_code, json_body).

    Raises 503 SERVICE_UNAVAILABLE if the service is down, too slow,
    or answers with something that is not JSON.
    """
    base_url = Config.SERVICES[service_key]
    unavailable = ServiceError(
        503,
        "SERVICE_UNAVAILABLE",
        f"{service_key.capitalize()} service is temporarily unavailable",
    )
    try:
        resp = requests.request(
            method, f"{base_url}{path}",
            json=json_body,
            timeout=Config.REQUEST_TIMEOUT,
        )
    except requests.exceptions.RequestException:
        raise unavailable
    try:
        body = resp.json()
    except ValueError:
        raise unavailable
    return resp.status_code, body


def is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def appointment_to_json(row):
    """Convert a DB row into JSON-safe values (timestamps become strings)."""
    out = dict(row)
    for key in ("created_at", "updated_at"):
        if out.get(key) is not None:
            out[key] = out[key].isoformat(sep=" ")
    return out




def insert_appointment(patient_id, doctor_id, slot_id, reason):
    """Insert a CONFIRMED appointment and return its new id."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
            "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
            (patient_id, doctor_id, slot_id, reason),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def set_status(appointment_id, status):
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s",
            (status, appointment_id),
        )
        conn.commit()
    finally:
        conn.close()


def transition_status(appointment_id, from_status, to_status):
    """Change the status only if it is still from_status.

    Returns the number of rows changed. 0 means somebody else changed it first
    (for example a double click on Cancel), so the caller answers 409.
    """
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (to_status, appointment_id, from_status),
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def load_doctor_appointments(doctor_id):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE doctor_id = %s "
            "ORDER BY appointment_id",
            (doctor_id,),
        )
        return cur.fetchall()
    finally:
        conn.close()


def load_appointment(appointment_id):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        return cur.fetchone()
    finally:
        conn.close()


def load_patient_appointments(patient_id):
    conn = get_db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT appointment_id, patient_id, doctor_id, slot_id, reason, status, "
            "created_at, updated_at FROM appointments WHERE patient_id = %s "
            "ORDER BY created_at DESC, appointment_id DESC",
            (patient_id,),
        )
        return cur.fetchall()
    finally:
        conn.close()




@app.get("/health")
def health():
    """Health check endpoint."""
    return jsonify({"service": Config.SERVICE_NAME, "status": "UP"}), 200


def validate_book_body():
    """Step 1 of the booking flow: all four fields present and valid."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ServiceError(400, "VALIDATION_ERROR", "Request body must be JSON")

    missing = [f for f in ("patient_id", "doctor_id", "slot_id", "reason") if f not in data]
    if missing:
        raise ServiceError(400, "VALIDATION_ERROR",
                           f"Missing required fields: {', '.join(missing)}")

    for field in ("patient_id", "doctor_id", "slot_id"):
        if not is_positive_int(data[field]):
            raise ServiceError(400, "VALIDATION_ERROR", f"'{field}' must be a positive integer")

    reason = data["reason"]
    if not isinstance(reason, str):
        raise ServiceError(400, "VALIDATION_ERROR", "'reason' must be a string")
    reason = reason.strip()
    if len(reason) > Config.REASON_MAX_LENGTH:
        raise ServiceError(400, "VALIDATION_ERROR",
                           f"'reason' must be at most {Config.REASON_MAX_LENGTH} characters")

    return data["patient_id"], data["doctor_id"], data["slot_id"], reason


def undo_booking(appointment_id, slot_id):
    """Compensation (step 6 failed): cancel the appointment, free the slot, cancel any invoice.

    Each undo step is tried on its own, so one failure never stops the other.
    """
    try:
        set_status(appointment_id, "CANCELLED")
    except Exception:
        app.logger.exception("Compensation failed: could not cancel appointment %s", appointment_id)
    try:
        call_service("PUT", "doctor", f"/api/slots/{slot_id}/release")
    except Exception:
        app.logger.exception("Compensation failed: could not release slot %s", slot_id)
    try:
        call_service("PUT", "billing", f"/api/billing/invoices/{appointment_id}/cancel")
    except Exception:
        app.logger.exception("Compensation: could not cancel invoice of appointment %s", appointment_id)


@app.post("/api/appointments/book")
def book():
    # 1. Validate the body
    patient_id, doctor_id, slot_id, reason = validate_book_body()

    # 2. The patient must exist
    status, _ = call_service("GET", "patient", f"/api/patients/{patient_id}")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Patient {patient_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Patient service is temporarily unavailable")

    # 3. The slot must exist and belong to the requested doctor
    status, slot = call_service("GET", "doctor", f"/api/slots/{slot_id}")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")
    if slot.get("doctor_id") != doctor_id:
        raise ServiceError(400, "VALIDATION_ERROR",
                           f"Slot {slot_id} does not belong to doctor {doctor_id}")

    
    status, doctor = call_service("GET", "doctor", f"/api/doctors/{doctor_id}")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")

    # 4. Reserve the slot (one atomic UPDATE inside the Doctor service)
    status, body = call_service("PUT", "doctor", f"/api/slots/{slot_id}/reserve")
    if status == 409:
        raise ServiceError(409, "SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Slot {slot_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")

    # 5. Save the appointment as CONFIRMED. If our own database fails,
    try:
        appointment_id = insert_appointment(patient_id, doctor_id, slot_id, reason)
    except Exception:
        try:
            call_service("PUT", "doctor", f"/api/slots/{slot_id}/release")
        except Exception:
            app.logger.exception("Compensation failed: could not release slot %s", slot_id)
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")

    # 6. Create the invoice. If this fails, undo steps 4 and 5 and answer 503.
    try:
        status, invoice = call_service(
            "POST", "billing", "/api/billing/invoices",
            {"appointment_id": appointment_id, "patient_id": patient_id, "doctor_id": doctor_id},
        )
        if status != 201:
            raise ServiceError(503, "SERVICE_UNAVAILABLE",
                               "Billing service is temporarily unavailable")
    except ServiceError:
        undo_booking(appointment_id, slot_id)
        raise ServiceError(503, "SERVICE_UNAVAILABLE",
                           "Billing service is temporarily unavailable, the booking was cancelled")

    # 7. Send the notification. If this fails, the booking still succeeds.
    notification = "FAILED"
    try:
        status, _ = call_service(
            "POST", "notification", "/api/notifications/send",
            {"appointment_id": appointment_id, "type": "CONFIRMED"},
        )
        if status == 201:
            notification = "SENT"
    except ServiceError:
        pass

    # 8. Booking response
    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": {
            "doctor_id": doctor["doctor_id"],
            "name": doctor["name"],
            "room": doctor["room"],
        },
        "slot": {
            "slot_id": slot["slot_id"],
            "slot_date": slot["slot_date"],
            "start_time": slot["start_time"],
        },
        "invoice": {
            "total": invoice["total"],
            "insurance_covered": invoice["insurance_covered"],
            "booking_fee": invoice["booking_fee"],
        },
        "notification": notification,
    }), 201


@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    row = load_appointment(appointment_id)
    if row is None:
        raise ServiceError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    return jsonify(appointment_to_json(row)), 200


def parse_iso_date(raw):
    """Accept only YYYY-MM-DD that is a real calendar date."""
    if raw is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        raise ServiceError(400, "VALIDATION_ERROR", "date must be in the format YYYY-MM-DD")
    try:
        datetime.strptime(raw, "%Y-%m-%d")
    except ValueError:
        raise ServiceError(400, "VALIDATION_ERROR", "date is not a valid calendar date")
    return raw


def parse_id_param(raw, name):
    if not raw.isascii() or not raw.isdigit() or int(raw) < 1:
        raise ServiceError(400, "VALIDATION_ERROR", f"{name} must be a positive integer")
    return int(raw)


def list_doctor_day(doctor_id, date):
    """F1: a doctor's appointments on one date.

    The appointments table has no date column, so every slot is read from the
    Doctor & Schedule Service and only the appointments on that date are kept.
    Each item also carries patient_name, slot_date and start_time for the dashboard.
    """
    status, _ = call_service("GET", "doctor", f"/api/doctors/{doctor_id}")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Doctor {doctor_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")

    slot_cache = {}
    patient_cache = {}
    result = []
    for row in load_doctor_appointments(doctor_id):
        slot_id = row["slot_id"]
        if slot_id not in slot_cache:
            status, slot = call_service("GET", "doctor", f"/api/slots/{slot_id}")
            if status == 404:
                slot_cache[slot_id] = None
            elif status == 200:
                slot_cache[slot_id] = slot
            else:
                raise ServiceError(503, "SERVICE_UNAVAILABLE",
                                   "Doctor service is temporarily unavailable")
        slot = slot_cache[slot_id]
        if slot is None or slot.get("slot_date") != date:
            continue

        patient_id = row["patient_id"]
        if patient_id not in patient_cache:
            status, patient = call_service("GET", "patient", f"/api/patients/{patient_id}")
            if status == 200:
                patient_cache[patient_id] = patient.get("name")
            elif status == 404:
                patient_cache[patient_id] = None
            else:
                raise ServiceError(503, "SERVICE_UNAVAILABLE",
                                   "Patient service is temporarily unavailable")

        item = appointment_to_json(row)
        item["patient_name"] = patient_cache[patient_id]
        item["slot_date"] = slot["slot_date"]
        item["start_time"] = slot["start_time"]
        result.append(item)

    result.sort(key=lambda a: (a["start_time"], a["appointment_id"]))
    return jsonify(result), 200


@app.get("/api/appointments")
def list_appointments():
    doctor_raw = request.args.get("doctor_id")
    if doctor_raw is not None:
        doctor_id = parse_id_param(doctor_raw.strip(), "doctor_id")
        date = parse_iso_date(request.args.get("date"))
        return list_doctor_day(doctor_id, date)

    raw = request.args.get("patient_id")
    if raw is None or raw.strip() == "":
        raise ServiceError(400, "VALIDATION_ERROR",
                           "patient_id (or doctor_id with date) query parameter is required")
    patient_id = parse_id_param(raw, "patient_id")

    rows = load_patient_appointments(patient_id)
    return jsonify([appointment_to_json(r) for r in rows]), 200



def notify(appointment_id, notif_type):
    """Best-effort notification. Never raises: returns "SENT" or "FAILED"."""
    try:
        status, _ = call_service(
            "POST", "notification", "/api/notifications/send",
            {"appointment_id": appointment_id, "type": notif_type},
        )
        return "SENT" if status == 201 else "FAILED"
    except ServiceError:
        return "FAILED"


def load_confirmed_or_fail(appointment_id):
    """Step 1 of cancel/complete: 404 if missing, 409 INVALID_STATUS if not CONFIRMED."""
    appt = load_appointment(appointment_id)
    if appt is None:
        raise ServiceError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if appt["status"] != "CONFIRMED":
        raise ServiceError(409, "INVALID_STATUS",
                           f"Only CONFIRMED appointments can be changed (current status: {appt['status']})")
    return appt


def undo_cancel(appointment_id, slot_id):
    """Billing failed after the slot was released: take the slot back and reopen the appointment.

    Returns True if everything was rolled back. If the slot was taken by someone
    else in the meantime, the appointment stays CANCELLED (never double-book).
    """
    try:
        status, _ = call_service("PUT", "doctor", f"/api/slots/{slot_id}/reserve")
        if status == 200:
            transition_status(appointment_id, "CANCELLED", "CONFIRMED")
            return True
        app.logger.error("Cancel rollback: slot %s could not be reserved again (status %s)", slot_id, status)
    except Exception:
        app.logger.exception("Cancel rollback failed for appointment %s", appointment_id)
    return False


@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    # 1. Load the appointment: 404 if missing, 409 INVALID_STATUS if not CONFIRMED
    appt = load_confirmed_or_fail(appointment_id)
    slot_id = appt["slot_id"]

    # 2. Set the status to CANCELLED (only if it is still CONFIRMED)
    if transition_status(appointment_id, "CONFIRMED", "CANCELLED") == 0:
        raise ServiceError(409, "INVALID_STATUS", "Appointment is no longer CONFIRMED")

    # 3. Release the slot so someone else can book it.
    
    try:
        status, _ = call_service("PUT", "doctor", f"/api/slots/{slot_id}/release")
        if status not in (200, 404, 409):
            raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")
    except ServiceError:
        transition_status(appointment_id, "CANCELLED", "CONFIRMED")
        raise ServiceError(503, "SERVICE_UNAVAILABLE",
                           "Doctor service is temporarily unavailable, the appointment was not cancelled")

    # 4. Cancel the invoice. 404 (no invoice) and 409 (already cancelled) are fine.
    try:
        status, _ = call_service("PUT", "billing", f"/api/billing/invoices/{appointment_id}/cancel")
        if status not in (200, 404, 409):
            raise ServiceError(503, "SERVICE_UNAVAILABLE", "Billing service is temporarily unavailable")
    except ServiceError:
        rolled_back = undo_cancel(appointment_id, slot_id)
        message = ("Billing service is temporarily unavailable, the appointment was not cancelled"
                   if rolled_back else
                   "Billing service is temporarily unavailable, please try again")
        raise ServiceError(503, "SERVICE_UNAVAILABLE", message)

    # 5. Notify. If this fails, the cancellation still succeeds.
    notification = notify(appointment_id, "CANCELLED")

    # 6. Return the updated appointment
    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notification
    return jsonify(result), 200


@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    # 1. Load the appointment: 404 if missing, 409 INVALID_STATUS if not CONFIRMED
    appt = load_confirmed_or_fail(appointment_id)

    # 2. Set the status to COMPLETED (only if it is still CONFIRMED)
    if transition_status(appointment_id, "CONFIRMED", "COMPLETED") == 0:
        raise ServiceError(409, "INVALID_STATUS", "Appointment is no longer CONFIRMED")

    # 3. Add one completed visit to the patient (this is how the loyalty discount is earned).
    
    try:
        status, _ = call_service("PUT", "patient", f"/api/patients/{appt['patient_id']}/visits")
    except ServiceError:
        transition_status(appointment_id, "COMPLETED", "CONFIRMED")
        raise ServiceError(503, "SERVICE_UNAVAILABLE",
                           "Patient service is temporarily unavailable, the visit was not completed")
    if status != 200:
        transition_status(appointment_id, "COMPLETED", "CONFIRMED")
        if status == 404:
            raise ServiceError(404, "NOT_FOUND", f"Patient {appt['patient_id']} not found")
        raise ServiceError(503, "SERVICE_UNAVAILABLE",
                           "Patient service is temporarily unavailable, the visit was not completed")

    # 4. Notify. If this fails, the visit is still completed.
    notification = notify(appointment_id, "COMPLETED")

    # 5. Return the updated appointment
    result = appointment_to_json(load_appointment(appointment_id))
    result["notification"] = notification
    return jsonify(result), 200




def update_appointment_slot(appointment_id, new_slot_id):
    """Update slot_id for a CONFIRMED appointment and return affected row count."""
    conn = get_db()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE appointments SET slot_id = %s "
            "WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (new_slot_id, appointment_id),
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def validate_reschedule_body():
    """Validate JSON body for PUT /api/appointments/{id}/reschedule."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ServiceError(400, "VALIDATION_ERROR", "Request body must be JSON")
    if "new_slot_id" not in data:
        raise ServiceError(400, "VALIDATION_ERROR", "Missing required field: new_slot_id")
    new_slot_id = data["new_slot_id"]
    if not is_positive_int(new_slot_id):
        raise ServiceError(400, "VALIDATION_ERROR", "'new_slot_id' must be a positive integer")
    return new_slot_id


def undo_reschedule_slots(new_slot_id, old_slot_id=None):
    """Compensate slot state if a later reschedule step fails."""
    try:
        call_service("PUT", "doctor", f"/api/slots/{new_slot_id}/release")
    except Exception:
        app.logger.exception("Reschedule compensation failed: could not release new slot %s", new_slot_id)
    if old_slot_id is not None:
        try:
            call_service("PUT", "doctor", f"/api/slots/{old_slot_id}/reserve")
        except Exception:
            app.logger.exception("Reschedule compensation failed: could not re-reserve old slot %s", old_slot_id)


@app.put("/api/appointments/<int:appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    """F2: Move a CONFIRMED appointment to another slot of the same doctor."""
    new_slot_id = validate_reschedule_body()

    appt = load_appointment(appointment_id)
    if appt is None:
        raise ServiceError(404, "NOT_FOUND", f"Appointment {appointment_id} not found")
    if appt["status"] != "CONFIRMED":
        raise ServiceError(
            409,
            "INVALID_STATUS",
            f"Only CONFIRMED appointments can be rescheduled (current status: {appt['status']})",
        )

    old_slot_id = appt["slot_id"]
    if new_slot_id == old_slot_id:
        raise ServiceError(400, "VALIDATION_ERROR", "New slot must be different from the current slot")

    # Verify the new slot exists and belongs to the same doctor
    status, new_slot = call_service("GET", "doctor", f"/api/slots/{new_slot_id}")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Slot {new_slot_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")
    if new_slot.get("doctor_id") != appt["doctor_id"]:
        raise ServiceError(
            400,
            "VALIDATION_ERROR",
            f"Slot {new_slot_id} does not belong to doctor {appt['doctor_id']}",
        )

    # Reserve the new slot first so two concurrent reschedules cannot double-book
    status, _ = call_service("PUT", "doctor", f"/api/slots/{new_slot_id}/reserve")
    if status == 409:
        raise ServiceError(409, "SLOT_NOT_AVAILABLE", f"Slot {new_slot_id} is already booked")
    if status == 404:
        raise ServiceError(404, "NOT_FOUND", f"Slot {new_slot_id} not found")
    if status != 200:
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Doctor service is temporarily unavailable")

    # Release the old slot; if this fails, release the newly reserved slot
    try:
        status, _ = call_service("PUT", "doctor", f"/api/slots/{old_slot_id}/release")
        if status != 200:
            raise ServiceError(503, "SERVICE_UNAVAILABLE", "Could not release old slot")
    except ServiceError:
        undo_reschedule_slots(new_slot_id)
        raise ServiceError(
            503,
            "SERVICE_UNAVAILABLE",
            "Doctor service is temporarily unavailable, reschedule was cancelled",
        )

    # Update our appointment's slot_id; invoice stays unchanged
    try:
        affected = update_appointment_slot(appointment_id, new_slot_id)
    except Exception:
        undo_reschedule_slots(new_slot_id, old_slot_id)
        raise ServiceError(503, "SERVICE_UNAVAILABLE", "Database is temporarily unavailable")
    if affected == 0:
        undo_reschedule_slots(new_slot_id, old_slot_id)
        raise ServiceError(409, "INVALID_STATUS", "Appointment is no longer CONFIRMED")

    # Best-effort notification: failure never rolls back a completed reschedule
    notification = "FAILED"
    try:
        status, _ = call_service(
            "POST",
            "notification",
            "/api/notifications/send",
            {"appointment_id": appointment_id, "type": "RESCHEDULED"},
        )
        if status == 201:
            notification = "SENT"
    except ServiceError:
        pass

    updated = load_appointment(appointment_id)
    result = appointment_to_json(updated)
    result["old_slot_id"] = old_slot_id
    result["slot"] = {
        "slot_id": new_slot["slot_id"],
        "slot_date": new_slot["slot_date"],
        "start_time": new_slot["start_time"],
    }
    result["notification"] = notification
    return jsonify(result), 200


if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG, threaded=True)
