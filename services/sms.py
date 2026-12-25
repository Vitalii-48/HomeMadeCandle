"""Імітація SMS: повідомлення йде в консоль і в ваш Telegram замість телефону.

Щоб підключити справжній SMS-шлюз, достатньо замінити тіло send_sms().
"""
import requests
from flask import current_app


def send_sms(phone: str, text: str) -> None:
    message = f"📩 SMS на {phone}\n{text}"
    print(message, flush=True)

    token = current_app.config.get("TELEGRAM_BOT_TOKEN")
    chat_id = current_app.config.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message},
            timeout=10,
        ).raise_for_status()
    except requests.RequestException as error:
        current_app.logger.warning("SMS не доставлено: %s", type(error).__name__)
