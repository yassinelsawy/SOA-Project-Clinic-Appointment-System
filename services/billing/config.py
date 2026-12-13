
from decimal import Decimal
import os


class Config:
    T = 20
    BOOKING_FEE = Decimal(20 + T)
    LOYALTY_THRESHOLD = 3 + (T % 3)
    LOYALTY_DISCOUNT = Decimal('0.10')  # 10% discount

    # This service
    PORT = 5003

    # Database (MySQL via mysql-connector-python)
    DB_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "clinic_user",
        "password": os.environ.get("CLINIC_DB_PASSWORD", ""),
        "database": "clinic_system",
    }

    # Other services this service calls (127.0.0.1 avoids the Windows IPv6 localhost 2s stall)
    DOCTOR_SERVICE_URL = "http://127.0.0.1:5002"
    PATIENT_SERVICE_URL = "http://127.0.0.1:5004"

    # Timeout (seconds) for every call to another service
    REQUEST_TIMEOUT = 3

    # Flask debug mode. Keep False for the demo: in debug mode a crash shows
    # Flask's HTML debugger instead of our JSON error.
    DEBUG = False
