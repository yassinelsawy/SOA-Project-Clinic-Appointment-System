from datetime import date, datetime, time, timedelta
from decimal import Decimal

import mysql.connector
from flask import Flask, jsonify, request

import config

app = Flask(__name__)

def error_response(code, message, status_code):
    response = {
        "error": {
            "code": code,
            "message": message
        }
    }

    return jsonify(response), status_code

def get_db_connection():
    if not config.DB_PASSWORD:
        raise RuntimeError(
            "CLINIC_DB_PASSWORD environment variable is not set."
        )

    connection = mysql.connector.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        database=config.DB_NAME,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        connection_timeout=config.DB_CONNECTION_TIMEOUT
    )

    return connection


def close_database_resources(cursor=None, connection=None):
    if cursor is not None:
        try:
            cursor.close()
        except mysql.connector.Error:
            pass

    if connection is not None:
        try:
            if connection.is_connected():
                connection.close()
        except mysql.connector.Error:
            pass

def convert_database_value(value):
    if isinstance(value, Decimal):
        return round(float(value), 2)

    if isinstance(value, date) and not isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())

        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60

        return f"{hours:02d}:{minutes:02d}"

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, time):
        return value.strftime("%H:%M")

    return value


def serialize_row(row):
    return {
        key: convert_database_value(value)
        for key, value in row.items()
    }


def find_doctor(cursor, doctor_id):
    sql = """
        SELECT
            doctor_id,
            name,
            specialty,
            consultation_fee,
            room
        FROM doctors
        WHERE doctor_id = %s
    """

    cursor.execute(sql, (doctor_id,))

    return cursor.fetchone()


def find_slot(cursor, slot_id):
    sql = """
        SELECT
            slot_id,
            doctor_id,
            slot_date,
            start_time,
            status
        FROM slots
        WHERE slot_id = %s
    """

    cursor.execute(sql, (slot_id,))

    return cursor.fetchone()

@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({
        "service": config.SERVICE_NAME,
        "status": "UP"
    }), 200

@app.route("/api/doctors", methods=["GET"])
def get_doctors():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        specialty = request.args.get("specialty", default=None)

        if specialty is not None:
            specialty = specialty.strip()

        if specialty:

            sql = """
                SELECT
                    doctor_id,
                    name,
                    specialty,
                    consultation_fee,
                    room
                FROM doctors
                WHERE specialty = %s
                ORDER BY doctor_id ASC
            """

            cursor.execute(sql, (specialty,))

        else:

            sql = """
                SELECT
                    doctor_id,
                    name,
                    specialty,
                    consultation_fee,
                    room
                FROM doctors
                ORDER BY doctor_id ASC
            """

            cursor.execute(sql)

        doctors = cursor.fetchall()

        result = [
            serialize_row(doctor)
            for doctor in doctors
        ]

        return jsonify(result), 200

    except (mysql.connector.Error, RuntimeError) as exc:
        app.logger.exception("Database error while retrieving doctors")

        return error_response(
            "SERVICE_UNAVAILABLE",
            "The Doctor Service database is temporarily unavailable.",
            503
        )

    finally:
        close_database_resources(cursor, connection)


@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        doctor = find_doctor(cursor, doctor_id)

        if doctor is None:
            return error_response(
                "NOT_FOUND",
                f"Doctor with ID {doctor_id} was not found.",
                404
            )

        return jsonify(serialize_row(doctor)), 200

    except (mysql.connector.Error, RuntimeError):
        app.logger.exception("Database error while retrieving doctor")

        return error_response(
            "SERVICE_UNAVAILABLE",
            "The Doctor Service database is temporarily unavailable.",
            503
        )

    finally:
        close_database_resources(cursor, connection)


@app.route(
    "/api/doctors/<int:doctor_id>/slots",
    methods=["GET"]
)

def get_doctor_slots(doctor_id):
    connection = None
    cursor = None

    try:
        requested_date = request.args.get("date", default=None)

        if requested_date is not None:

            requested_date = requested_date.strip()

            if not requested_date:
                return error_response(
                    "VALIDATION_ERROR",
                    "The date parameter cannot be empty.",
                    400
                )

            try:
                # Strictly validate YYYY-MM-DD.
                date.fromisoformat(requested_date)

            except ValueError:
                return error_response(
                    "VALIDATION_ERROR",
                    "Date must use YYYY-MM-DD format.",
                    400
                )

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        doctor = find_doctor(cursor, doctor_id)

        if doctor is None:
            return error_response(
                "NOT_FOUND",
                f"Doctor with ID {doctor_id} was not found.",
                404
            )

        if requested_date:

            sql = """
                SELECT
                    slot_id,
                    doctor_id,
                    slot_date,
                    start_time,
                    status
                FROM slots
                WHERE doctor_id = %s
                  AND slot_date = %s
                  AND status = 'AVAILABLE'
                ORDER BY slot_date ASC, start_time ASC
            """

            cursor.execute(
                sql,
                (doctor_id, requested_date)
            )

        else:

            sql = """
                SELECT
                    slot_id,
                    doctor_id,
                    slot_date,
                    start_time,
                    status
                FROM slots
                WHERE doctor_id = %s
                  AND status = 'AVAILABLE'
                ORDER BY slot_date ASC, start_time ASC
            """

            cursor.execute(sql, (doctor_id,))

        slots = cursor.fetchall()

        result = [
            serialize_row(slot)
            for slot in slots
        ]

        return jsonify(result), 200

    except (mysql.connector.Error, RuntimeError):
        app.logger.exception("Database error while retrieving doctor slots")

        return error_response(
            "SERVICE_UNAVAILABLE",
            "The Doctor Service database is temporarily unavailable.",
            503
        )

    finally:
        close_database_resources(cursor, connection)


@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        slot = find_slot(cursor, slot_id)

        if slot is None:
            return error_response(
                "NOT_FOUND",
                f"Slot with ID {slot_id} was not found.",
                404
            )

        return jsonify(serialize_row(slot)), 200

    except (mysql.connector.Error, RuntimeError):
        app.logger.exception("Database error while retrieving slot")

        return error_response(
            "SERVICE_UNAVAILABLE",
            "The Doctor Service database is temporarily unavailable.",
            503
        )

    finally:
        close_database_resources(cursor, connection)


@app.route(
    "/api/slots/<int:slot_id>/reserve",
    methods=["PUT"]
)
def reserve_slot(slot_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            UPDATE slots
            SET status = 'BOOKED'
            WHERE slot_id = %s
              AND status = 'AVAILABLE'
        """

        cursor.execute(sql, (slot_id,))

        if cursor.rowcount == 0:

            slot = find_slot(cursor, slot_id)

            if slot is None:
                connection.rollback()

                return error_response(
                    "NOT_FOUND",
                    f"Slot with ID {slot_id} was not found.",
                    404
                )

            connection.rollback()

            return error_response(
                "SLOT_NOT_AVAILABLE",
                f"Slot with ID {slot_id} is already booked.",
                409
            )

        connection.commit()

        slot = find_slot(cursor, slot_id)

        return jsonify({
            "message": "Slot reserved successfully.",
            "slot": serialize_row(slot)
        }), 200

    except (mysql.connector.Error, RuntimeError):
        if connection is not None:
            try:
                connection.rollback()
            except mysql.connector.Error:
                pass

        app.logger.exception("Database error while reserving slot")

        return error_response(
            "SERVICE_UNAVAILABLE",
            "The Doctor Service database is temporarily unavailable.",
            503
        )

    finally:
        close_database_resources(cursor, connection)

@app.route(
    "/api/slots/<int:slot_id>/release",
    methods=["PUT"]
)
def release_slot(slot_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            UPDATE slots
            SET status = 'AVAILABLE'
            WHERE slot_id = %s
              AND status = 'BOOKED'
        """

        cursor.execute(sql, (slot_id,))

        if cursor.rowcount == 0:

            slot = find_slot(cursor, slot_id)

            # Slot does not exist.
            if slot is None:
                connection.rollback()

                return error_response(
                    "NOT_FOUND",
                    f"Slot with ID {slot_id} was not found.",
                    404
                )

            connection.rollback()

            return error_response(
                "INVALID_STATUS",
                f"Slot with ID {slot_id} is already available.",
                409
            )

        connection.commit()

        slot = find_slot(cursor, slot_id)

        return jsonify({
            "message": "Slot released successfully.",
            "slot": serialize_row(slot)
        }), 200

    except (mysql.connector.Error, RuntimeError):
        if connection is not None:
            try:
                connection.rollback()
            except mysql.connector.Error:
                pass

        app.logger.exception("Database error while releasing slot")

        return error_response(
            "SERVICE_UNAVAILABLE",
            "The Doctor Service database is temporarily unavailable.",
            503
        )

    finally:
        close_database_resources(cursor, connection)


@app.errorhandler(404)
def handle_unknown_route(error):
    return error_response(
        "NOT_FOUND",
        "The requested API endpoint does not exist.",
        404
    )


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return error_response(
        "METHOD_NOT_ALLOWED",
        "The HTTP method is not supported for this endpoint.",
        405
    )


@app.errorhandler(500)
def handle_internal_server_error(error):
    app.logger.exception("Unexpected internal server error")

    return error_response(
        "INTERNAL_SERVER_ERROR",
        "An unexpected server error occurred.",
        500
    )

if __name__ == "__main__":

    print(f"{config.CLINIC_NAME} - Doctor & Schedule Service")
    print(f"Service: {config.SERVICE_NAME}")
    print(f"Host:    {config.HOST}")
    print(f"Port:    {config.PORT}")

    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG
    )
