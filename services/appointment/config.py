import os


class Config:
    # Team data: T is the team number, everything else is derived from it
    T = 20
    CLINIC_NAME = f"MediBook-{T}"                   # MediBook-20
    BOOKING_FEE = 20 + T                            # 40
    LOYALTY_THRESHOLD = 3 + (T % 3)                 # 5
    LOYALTY_DISCOUNT_PERCENT = 10

    # This service
    SERVICE_NAME = "appointment"                    # what /health returns
    HOST = "127.0.0.1"
    PORT = 5001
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

    # Services this one calls (Phase 2/3)
    SERVICES = {
        "doctor": "http://localhost:5002",
        "billing": "http://localhost:5003",
        "patient": "http://localhost:5004",
        "notification": "http://localhost:5005",
    }

    # Ground rule 5: timeout=3 on every call to another service
    REQUEST_TIMEOUT = 3
