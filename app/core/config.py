import os

from dotenv import load_dotenv
from slowapi import Limiter
from slowapi.util import get_remote_address

load_dotenv()

class CSV:
    delimiter = "," # Delimiter used in CSV files for import/export substitutions.

class Database:
    SQLAlchemy_URL = "sqlite+aiosqlite:///example.db"  # Can be changed to a different database URL if needed (ex. PostgreSQL, MySQL, etc.)
    POOL_SIZE = 5
    MAX_OVERFLOW = 10
    POOL_RECYCLE = 3600
    POOL_TIMEOUT = 30

class Documents:
    PUBLIC_URL = "/media/documents" # URL path for serving documents (e.g., statutes). This is the URL that will be used in the frontend to access the documents.
    LOCAL_PATH = "storage" # Local directory where documents are stored. This should be a secure location on the server that is not publicly accessible, and the application will serve files from this directory through the PUBLIC_URL.
    STATUTE_FILENAME = "statut-szkoly.pdf"

class Uvicorn:
    HOST = "127.0.0.1" # For production you should use localhost (127.0.0.1) + reverse proxy (e.g., Nginx) 
    PORT = 8000
    WORKERS = 1 # For production recommend to set 4+ workers
    
class Main:
    SECRET_KEY = os.getenv("SECRET_KEY") 
    HTTPS: bool = False  # Set to True if running behind HTTPS (e.g., with a reverse proxy like Nginx)
    DEBUG: bool = True  # Set to False in production
    LANGUAGE_CODE = "pl-PL"
    TIME_ZONE = "Europe/Warsaw"
    
class Redis:
    HOST = "127.0.0.1"
    PORT = 6379
    DB = 0
    
    @staticmethod
    def get_redis_url():
        return f"redis://{Redis.HOST}:{Redis.PORT}/{Redis.DB}"


class SMTP: # Email configuration for sending notifications from contact page
    HOST = "smtp.gmail.com"
    PORT = 465 
    FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL")
    PASSWORD = os.getenv("SMTP_PASSWORD")  

class Timings:
    ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES = 7 * (24 * 60)
    TEACHER_ACCESS_TOKEN_EXPIRE_MINUTES = 30
    CACHE_RESPONSE_SECONDS = 30
    FRONTEND_REFRESH_INTERVAL_SECONDS = 60  # Interval that frontend requests new data (0 to disable this option)
    
    # Scheduled deletion of outdated records (daily at specified time). Example: 00:00:01 AM
    OUTDATED_DELETE_HOUR = 0
    OUTDATED_DELETE_MINUTE = 0
    OUTDATED_DELETE_SECOND = 1

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["3000/hour"],
    storage_uri=Redis.get_redis_url(),
)