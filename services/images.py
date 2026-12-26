import os
import uuid
from io import BytesIO

from PIL import Image
from supabase import create_client

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
PREVIEW_SIZE = (200, 200)
BUCKET = "images_candles"


def _get_supabase():
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_KEY")
    if not url or not key:
        raise RuntimeError("SUPABASE_URL або SUPABASE_KEY не задані у .env")
    return create_client(url, key)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_image(file_storage) -> tuple[str, str]:
    if not allowed_file(file_storage.filename):
        raise ValueError(f"Недопустиме розширення файлу: {file_storage.filename}")

    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    preview_name = f"preview_{unique_name}"

    file_bytes = file_storage.read()
    # Validate before uploading, so no junk is left in storage
    try:
        Image.open(BytesIO(file_bytes)).verify()
    except Exception as error:
        raise ValueError("Файл пошкоджений або не є зображенням") from error
    supabase = _get_supabase()

    supabase.storage.from_(BUCKET).upload(unique_name, file_bytes)

    img = Image.open(BytesIO(file_bytes))
    if ext in ("jpg", "jpeg", "webp"):
        img = img.convert("RGB")
    img.thumbnail(PREVIEW_SIZE)
    buf = BytesIO()
    img.save(buf, format="PNG")
    supabase.storage.from_(BUCKET).upload(preview_name, buf.getvalue())

    return unique_name, preview_name


def get_image_url(filename: str) -> str | None:
    if not filename:
        return None
    url = os.environ.get("SUPABASE_URL")
    return f"{url}/storage/v1/object/public/{BUCKET}/{filename}"


def delete_images(filenames: list[str]) -> None:
    filenames = [f for f in filenames if f]
    if not filenames:
        return
    _get_supabase().storage.from_(BUCKET).remove(filenames)
