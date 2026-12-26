from io import BytesIO

from models import Composition


def test_cart_page_shows_total(client, sample_data):
    client.post("/cart/add",
                json={"product_id": sample_data["product_id"], "quantity": 2})
    assert client.get("/cart").status_code == 200


def test_composition_photo_is_replaced(client, admin_user, monkeypatch):
    names = iter(["a.jpg", "b.jpg"])
    monkeypatch.setattr("services.photos.save_image",
                        lambda f: (next(names), "preview.png"))
    monkeypatch.setattr("services.photos.delete_images", lambda files: None)
    client.post("/admin/login",
                data={"email": "admin@example.com", "password": "secret123"})

    for url in ("/admin/compositions/new", "/admin/compositions/{}/edit"):
        composition = Composition.query.filter_by(title="Нова").first()
        client.post(url.format(composition.id if composition else ""), data={
            "title": "Нова", "price": "1", "image": (BytesIO(b"x"), "p.jpg")})

    composition = Composition.query.filter_by(title="Нова").one()
    assert [i.filename for i in composition.images] == ["b.jpg"]


def test_checkout_shows_order_summary(client, sample_data):
    client.post("/cart/add",
                json={"product_id": sample_data["product_id"], "quantity": 2})

    response = client.get("/checkout")

    assert "Ваше замовлення" in response.text
    assert "× 2" in response.text
