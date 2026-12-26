"""Підтвердження телефону: сайт створює token, бот отримує контакт клієнта."""
import secrets
import time
from datetime import datetime, timedelta, timezone

import requests
from flask import current_app

from extensions import db
from models import PhoneVerification, TelegramUser

LIFETIME = timedelta(minutes=10)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def create_request() -> str:
    token = secrets.token_urlsafe(16)
    db.session.add(PhoneVerification(token=token, created_at=_now()))
    db.session.commit()
    return token


def get_active(token: str) -> PhoneVerification | None:
    item = db.session.get(PhoneVerification, token) if token else None
    if not item or _now() - item.created_at > LIFETIME:
        return None
    return item


def _call(method: str, **payload) -> dict:
    token = current_app.config["TELEGRAM_BOT_TOKEN"]
    url = f"https://api.telegram.org/bot{token}/{method}"
    response = requests.post(url, json=payload, timeout=40)
    response.raise_for_status()
    return response.json()


def _reply(chat_id: int, text: str, markup: dict | None = None) -> None:
    extra = {"reply_markup": markup} if markup else {}
    _call("sendMessage", chat_id=chat_id, text=text, **extra)


def handle_update(update: dict) -> None:
    message = update.get("message") or {}
    if message.get("chat", {}).get("type") != "private":
        return
    chat_id = message["chat"]["id"]
    text = message.get("text", "")
    contact = message.get("contact")

    if text.startswith("/start "):
        item = get_active(text.split(maxsplit=1)[1])
        if not item or item.phone:
            _reply(chat_id, "Посилання застаріло. Почніть спочатку на сайті.")
            return
        item.chat_id = chat_id
        db.session.commit()
        button = {"text": "📱 Поділитися контактом", "request_contact": True}
        _reply(
            chat_id,
            "Підтверджуйте, лише якщо ви самі зараз оформлюєте замовлення.",
            {"keyboard": [[button]], "resize_keyboard": True, "one_time_keyboard": True},
        )
    elif contact:
        # чужий пересланий контакт не приймаємо
        if contact.get("user_id") != message.get("from", {}).get("id"):
            _reply(chat_id, "Надішліть власний контакт кнопкою нижче.")
            return
        item = (PhoneVerification.query.filter_by(chat_id=chat_id, phone=None)
                .order_by(PhoneVerification.created_at.desc()).first())
        if not item or not get_active(item.token):
            _reply(chat_id, "Запит застарів. Почніть спочатку на сайті.")
            return
        item.phone = "+" + contact["phone_number"].lstrip("+")
        TelegramUser.query.filter(
            (TelegramUser.chat_id == chat_id) | (TelegramUser.phone == item.phone)
        ).delete()
        db.session.add(TelegramUser(phone=item.phone, chat_id=chat_id))
        db.session.commit()
        _reply(chat_id, "✅ Номер підтверджено. Поверніться на сайт.",
               {"remove_keyboard": True})


def run_polling() -> None:
    """Опитує Telegram, поки не натиснуто Ctrl+C."""
    offset = 0
    while True:
        try:
            for update in _call("getUpdates", offset=offset, timeout=30)["result"]:
                offset = update["update_id"] + 1
                handle_update(update)
        except requests.RequestException as error:
            # текст помилки не друкуємо: в URL є токен бота
            print("Помилка Telegram:", type(error).__name__)
            time.sleep(5)
        finally:
            db.session.remove()


def set_webhook(site_url: str) -> None:
    """Каже Telegram надсилати повідомлення бота на сайт."""
    _call(
        "setWebhook",
        url=f"{site_url.rstrip('/')}/telegram/webhook",
        secret_token=current_app.config["TELEGRAM_WEBHOOK_SECRET"],
        allowed_updates=["message"],
    )


def delete_webhook() -> None:
    """Вимикає webhook, щоб знову працював локальний polling."""
    _call("deleteWebhook")
