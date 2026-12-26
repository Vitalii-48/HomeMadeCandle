import os
from dotenv import load_dotenv

load_dotenv()


class Config:

    SECRET_KEY = os.environ.get("HMC_SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = (os.environ.get("HMC_DATABASE_URL") or "").replace(
        "postgres://", "postgresql://", 1
    )
    # Supabase drops idle connections, so check them before use
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Without @. When set, phone verification goes through this bot
    TELEGRAM_BOT_USERNAME = os.environ.get("TELEGRAM_BOT_USERNAME")

    TELEGRAM_WEBHOOK_SECRET = os.environ.get("TELEGRAM_WEBHOOK_SECRET")

    # Demo data is used when the key is empty
    NOVA_POSHTA_API_KEY = os.environ.get("NOVA_POSHTA_API_KEY")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAX_CONTENT_LENGTH = 10 * 1024 * 1024


    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
