import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

class Config:
    TELEGRAM_API_ID: int = int(os.getenv("TELEGRAM_API_ID", "0"))
    TELEGRAM_API_HASH: str = os.getenv("TELEGRAM_API_HASH", "")
    TELEGRAM_STRING_SESSION: str = os.getenv("TELEGRAM_STRING_SESSION", "")

    COLLEGE_GROUP_ID: str = os.getenv("COLLEGE_GROUP_ID", "")

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # Notifications
    EMAIL_NOTIFY_ALL: bool = os.getenv("EMAIL_NOTIFY_ALL", "true").lower() in ("true", "1", "yes")
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASS: str = os.getenv("SMTP_PASS", "")
    NOTIFY_EMAIL: str = os.getenv("NOTIFY_EMAIL", "")

    # Fallback / optional ntfy push
    NTFY_TOPIC: str = os.getenv("NTFY_TOPIC", "")

    # Timezone & DB
    TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Kolkata")
    DB_PATH: str = os.getenv("DB_PATH", "college_reminder.db")

config = Config()
