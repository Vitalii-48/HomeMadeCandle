"""Тести на виправлені баги, щоб вони не повернулися після рефакторингу."""
from datetime import date

from extensions import db
from models import Order
from services.orders import generate_order_number


def make_order(number):
    order = Order(
        order_number=number, customer_name="Тест", phone="+380991112233",
        contact_method="phone", delivery_type="pickup", status="new",
        total_amount=100,
    )
    db.session.add(order)
    db.session.commit()
    return order


def test_order_number_is_unique_after_delete(app):
    prefix = date.today().strftime("%Y%m%d")
    first = make_order(f"{prefix}-0001")
    make_order(f"{prefix}-0002")
    db.session.delete(first)
    db.session.commit()

    assert generate_order_number() == f"{prefix}-0003"


def test_cannot_view_someone_elses_order(app, client):
    order = make_order("20260101-0001")

    assert client.get(f"/order/success/{order.id}").status_code == 404


def test_nova_poshta_requires_warehouse(app, client, sample_data):
    phone = "+380991112233"
    client.post("/cart/add", json={"product_id": sample_data["product_id"]})
    with client.session_transaction() as session:
        session["phone_verified"] = phone

    response = client.post("/checkout", data={
        "name": "Тест", "phone": phone, "contact_method": "phone",
        "delivery_type": "nova_poshta", "np_city_name": "Вінниця",
    })

    assert response.status_code == 200
    assert Order.query.count() == 0


def test_demo_code_order_is_marked_unverified(app, client, sample_data):
    phone = "+380991112233"
    client.post("/cart/add", json={"product_id": sample_data["product_id"]})
    code = client.post("/verify/send", json={"phone": phone}).json["demo_code"]
    assert client.post("/verify/check", json={"phone": phone, "code": code}).json["ok"]
    form = {"name": "Тест", "phone": phone, "delivery_type": "pickup"}

    app.config["TELEGRAM_BOT_USERNAME"] = "test_bot"
    client.post("/checkout", data={**form, "contact_method": "telegram"})
    assert Order.query.count() == 0

    client.post("/checkout", data={**form, "contact_method": "phone"})
    assert Order.query.one().phone_verified is False
