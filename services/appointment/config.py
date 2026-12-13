import os


class Config:
    T = 20
    CLINIC_NAME = f"MediBook-{T}"                   
    BOOKING_FEE = 20 + T                            
    LOYALTY_THRESHOLD = 3 + (T % 3)                 
    LOYALTY_DISCOUNT_PERCENT = 10

    SERVICE_NAME = "appointment"                    
    HOST = "127.0.0.1"
    PORT = 5001
    DEBUG = False

    DB_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "clinic_user",
        "password": os.environ.get("CLINIC_DB_PASSWORD", ""),
        "database": "clinic_system",
        "connection_timeout": 5,
    }

    # 127.0.0.1 avoids the Windows IPv6 localhost 2s stall
    SERVICES = {
        "doctor": "http://127.0.0.1:5002",
        "billing": "http://127.0.0.1:5003",
        "patient": "http://127.0.0.1:5004",
        "notification": "http://127.0.0.1:5005",
    }

    REQUEST_TIMEOUT = 3

    REASON_MAX_LENGTH = 255
