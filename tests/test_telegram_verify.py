from services import telegram_verify as tv


def message(**extra):
    return {"message": {"chat": {"id": 5, "type": "private"}, "from": {"id": 5}, **extra}}


def test_only_own_contact_verifies_phone(app, monkeypatch):
    monkeypatch.setattr(tv, "_reply", lambda *a, **k: None)
    with app.app_context():
        token = tv.create_request()
        tv.handle_update(message(text=f"/start {token}"))
        tv.handle_update(message(contact={"user_id": 9, "phone_number": "380991112233"}))
        assert tv.get_active(token).phone is None
        tv.handle_update(message(contact={"user_id": 5, "phone_number": "380991112233"}))
        assert tv.get_active(token).phone == "+380991112233"


def test_webhook_requires_secret(app, client):
    app.config["TELEGRAM_WEBHOOK_SECRET"] = "s3cret"
    header = "X-Telegram-Bot-Api-Secret-Token"

    assert client.post("/telegram/webhook", json={}).status_code == 403
    response = client.post("/telegram/webhook", json={}, headers={header: "s3cret"})
    assert response.status_code == 200
