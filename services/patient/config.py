import os

# Team data
TEAM_NUMBER = 20
CLINIC_NAME = f"MediBook-{TEAM_NUMBER}"            # MediBook-20
BOOKING_FEE = 20 + TEAM_NUMBER                      # 40
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)           # 5

# Patient service
SERVICE_NAME = "patient"                            # what /health returns
PORT = 5004


DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "clinic_user",
    "password": os.environ.get("CLINIC_DB_PASSWORD", ""),   # from setx, never typed here
    "database": "clinic_system",
}

# Services base URLs (127.0.0.1 avoids the Windows IPv6 localhost 2s stall)
SERVICES = {
    "appointment": "http://127.0.0.1:5001",
    "doctor": "http://127.0.0.1:5002",
    "billing": "http://127.0.0.1:5003",
    "patient": "http://127.0.0.1:5004",
    "notification": "http://127.0.0.1:5005",
}

REQUEST_TIMEOUT = 3                                 # ground rule 5: timeout=3