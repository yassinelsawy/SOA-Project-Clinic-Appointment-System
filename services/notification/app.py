"""MediBook-20 Notification Service (port 5005).

Owns table: notification_log.
Calls (Phase 2): Appointment, Patient, Doctor & Schedule, and Billing services.
"""

import mysql.connector
import requests
from flask import Flask, jsonify

from config import Config

app = Flask(__name__)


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


# ---------------------------------------------------------------------------
# Phase 1 endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    """Health check endpoint."""
    return jsonify({"service": Config.SERVICE_NAME, "status": "UP"}), 200


if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)

