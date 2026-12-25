from flask import abort, current_app, jsonify, session

from services.telegram_verify import create_request, get_active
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
    return jsonify({"verified": True, "phone": item.phone})
