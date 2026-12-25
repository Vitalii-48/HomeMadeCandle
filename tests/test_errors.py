from models import Product


def test_unknown_page_uses_custom_404(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "Такої сторінки немає" in response.text


def test_admin_rejects_letters_and_duplicate_sku(client, admin_user, sample_data):
    client.post("/admin/login", data={"email": "admin@example.com", "password": "secret123"})

    for data in ({"sku": "2", "name": "A", "price": "abc"},
                 {"sku": "1001", "name": "A", "price": "10"}):
        assert client.post("/admin/products/edit", data=data).status_code == 302

    assert Product.query.count() == 1
