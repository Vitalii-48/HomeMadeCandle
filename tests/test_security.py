from io import BytesIO

import pytest
from werkzeug.datastructures import FileStorage

from services.images import save_image


def test_login_is_locked_after_five_failures(client, admin_user):
    data = {"email": "admin@example.com", "password": "wrong"}
    for _ in range(5):
        assert client.post("/admin/login", data=data).status_code == 200

    data["password"] = "secret123"
    assert client.post("/admin/login", data=data).status_code == 429


def test_broken_image_is_rejected_before_upload(app):
    file = FileStorage(stream=BytesIO(b"not an image"), filename="photo.jpg")
    with pytest.raises(ValueError):
        save_image(file)
