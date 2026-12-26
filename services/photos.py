# services/photos.py
# Зв'язок завантажених фото з товарами та композиціями (commit робить маршрут)
from sqlalchemy import func, select

from extensions import db
from models import Composition, CompositionImage, ProductImage
from services.images import delete_images, save_image


def add_product_photos(product_id: int, files: list) -> tuple[int, list[str]]:
    """Додає фото в кінець галереї. Повертає кількість збережених і помилки."""
    last = db.session.scalar(
        select(func.max(ProductImage.sort_order))
        .where(ProductImage.product_id == product_id)
    )
    next_order = 0 if last is None else last + 1
    saved, errors = 0, []
    for file in files:
        if not file or not file.filename:
            continue
        try:
            filename, preview = save_image(file)
        except Exception as error:
            errors.append(f"Помилка завантаження {file.filename}: {error}")
            continue
        db.session.add(ProductImage(
            product_id=product_id, filename=filename,
            preview_filename=preview, sort_order=next_order + saved,
        ))
        saved += 1
    return saved, errors


def delete_composition_photos(composition: Composition) -> None:
    """Видаляє файли фото композиції зі сховища."""
    delete_images([n for i in composition.images for n in (i.filename, i.preview_filename)])


def replace_composition_photo(composition: Composition, file) -> str | None:
    """Замінює фото композиції. Повертає текст помилки або None."""
    if not file or not file.filename:
        return None
    try:
        # спочатку зберігаємо нове фото, і лише потім видаляємо старі
        filename, preview = save_image(file)
        delete_composition_photos(composition)
    except Exception as error:
        return f"Помилка завантаження: {error}"
    composition.images = [
        CompositionImage(filename=filename, preview_filename=preview)
    ]
    return None
