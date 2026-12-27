from extensions import db
from models import ColorPalette


def test_palette_shows_modifier_as_percent(client, admin_user):
    db.session.add(ColorPalette(color_name="Синій", color_hex="#0000ff", price_modifier=10))
    db.session.commit()
    client.post("/admin/login",
                data={"email": "admin@example.com", "password": "secret123"})

    page = client.get("/admin/palette").text

    assert "+10%" in page
    assert "+1000%" not in page
