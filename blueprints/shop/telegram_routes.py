from hmac import compare_digest

from flask import abort, current_app, jsonify, request, session

from extensions import csrf
from services import verification
from services.telegram_verify import create_request, get_active, handle_update
from . import bp


@bp.route("/verify/telegram/start", methods=["POST"])
def telegram_start():
    bot = current_app.config.get("TELEGRAM_BOT_USERNAME")
    if not bot:
        abort(404)
    verification.reset()
    session["tg_token"] = create_request()
    return jsonify({"url": f"https://t.me/{bot}?start={session['tg_token']}"})


@bp.route("/verify/telegram/status")
def telegram_status():
    item = get_active(session.get("tg_token"))
    if not item or not item.phone:
        return jsonify({"verified": False})
    verification.confirm(item.phone, by="telegram")
    return jsonify({"verified": True, "phone": item.phone})


@bp.route("/telegram/webhook", methods=["POST"])
# Called by Telegram: protected by the secret header instead of CSRF
@csrf.exempt
def telegram_webhook():
    secret = current_app.config.get("TELEGRAM_WEBHOOK_SECRET")
    received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not secret or not compare_digest(received.encode(), secret.encode()):
        abort(403)
    handle_update(request.get_json(silent=True) or {})
    return "", 200
