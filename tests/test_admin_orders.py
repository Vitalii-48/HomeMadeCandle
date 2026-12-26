from extensions import db
from models import Order


def test_admin_confirms_phone_and_filters_orders(client, admin_user):
    order = Order(order_number="20260101-0001", customer_name="Тест",
                  phone="+380991112233", contact_method="phone",
                  delivery_type="pickup", status="new", total_amount=100,
                  comment="Подзвоніть увечері")
    db.session.add(order)
    db.session.commit()
    client.post("/admin/login",
                data={"email": "admin@example.com", "password": "secret123"})

    page = client.get("/admin/orders").text
    assert "Подзвоніть увечері" in page
    assert "None" not in page
    assert "нових: 1" in client.get("/admin/").text

    client.post(f"/admin/orders/{order.id}/confirm_phone")

    assert db.session.get(Order, order.id).phone_verified is True
    page = client.get("/admin/orders?status=sent").text
    assert "Замовлень немає." in page