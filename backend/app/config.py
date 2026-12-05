"""read credential from .env"""

import os
from dotenv import load_dotenv

load_dotenv()

FIRST_DATA_YEAR = 2001


class Settings:
    DB_HOST = os.getenv("DB_HOST")
    DB_PORT = int(os.getenv("DB_PORT"))
    DB_NAME = os.getenv("DB_NAME")
    DB_USER = os.getenv("DB_USER")
    DB_PASSWORD = os.getenv("DB_PASSWORD")
    DB_SSLMODE = os.getenv("DB_SSLMODE")
    CORS_ORIGINS = [o.strip() for o in os.environ["CORS_ORIGINS"].split(",")]

settings = Settings()
