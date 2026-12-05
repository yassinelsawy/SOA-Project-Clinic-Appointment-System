import os


TEAM_NUMBER = 20

CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"
BOOKING_FEE = 20 + TEAM_NUMBER
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)
LOYALTY_DISCOUNT_PERCENT = 10


SERVICE_NAME = "doctor"

HOST = os.getenv("DOCTOR_HOST", "127.0.0.1")
PORT = int(os.getenv("DOCTOR_PORT", "5002"))
DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"


DB_HOST = os.getenv("CLINIC_DB_HOST", "localhost")
DB_PORT = int(os.getenv("CLINIC_DB_PORT", "3306"))
DB_NAME = os.getenv("CLINIC_DB_NAME", "clinic_system")
DB_USER = os.getenv("CLINIC_DB_USER", "clinic_user")
DB_PASSWORD = os.getenv("CLINIC_DB_PASSWORD", "")
DB_CONNECTION_TIMEOUT = 5

DOCTORS_TABLE = "doctors"
SLOTS_TABLE = "slots"
