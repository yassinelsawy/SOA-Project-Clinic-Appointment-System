"""Configuration for the MediBook-20 Notification Service."""

import os


class Config:
    """Service, database, and team settings derived from team number T."""

    T = 20
    CLINIC_NAME = f"MediBook-{T}"
    BOOKING_FEE = 20 + T
    LOYALTY_THRESHOLD = 3 + (T % 3)
    LOYALTY_DISCOUNT_PERCENT = 10

    # This service
    SERVICE_NAME = "notification"
    HOST = "127.0.0.1"
    PORT = 5005
    # Keep False so errors always return JSON instead of Flask's HTML debugger
    DEBUG = False

    # Database (MySQL via mysql-connector-python)
    DB_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "clinic_user",
        "password": os.environ.get("CLINIC_DB_PASSWORD", ""),
        "database": "clinic_system",
    }

    # Downstream services called in Phase 2 (127.0.0.1 avoids Windows IPv6 localhost 2s stall)
    SERVICES = {
        "appointment": "http://127.0.0.1:5001",
        "doctor": "http://127.0.0.1:5002",
        "billing": "http://127.0.0.1:5003",
        "patient": "http://127.0.0.1:5004",
    }
    REQUEST_TIMEOUT = 3

