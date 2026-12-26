from hmac import compare_digest

from flask import abort, current_app, jsonify, request, session

from extensions import csrf
from services.telegram_verify import create_request, get_active, handle_update
from . import bp


@bp.route("/verify/telegram/start", methods=["POST"])
def telegram_start():
    bot = current_app.config.get("TELEGRAM_BOT_USERNAME")
    if not bot:
        abort(404)
    session.pop("phone_verified", None)
    session["tg_token"] = create_request()
    return jsonify({"url": f"https://t.me/{bot}?start={session['tg_token']}"})


@bp.route("/verify/telegram/status")
def telegram_status():
    item = get_active(session.get("tg_token"))
    if not item or not item.phone:
        return jsonify({"verified": False})
    session["phone_verified"] = item.phone
    session["phone_verified_by"] = "telegram"
    return jsonify({"verified": True, "phone": item.phone})


@bp.route("/telegram/webhook", methods=["POST"])
@csrf.exempt  # запит надсилає Telegram, замість CSRF перевіряємо секрет
def telegram_webhook():
    secret = current_app.config.get("TELEGRAM_WEBHOOK_SECRET")
    received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not secret or not compare_digest(received.encode(), secret.encode()):
        abort(403)
    handle_update(request.get_json(silent=True) or {})
    return "", 200
