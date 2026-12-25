"""Перевірка даних форм адмінки до того, як вони потраплять у маршрут."""
import re

from flask import flash, redirect, request, url_for

from models import Product
from . import bp

NUMBER_FIELDS = {
    "price": "Ціна", "length": "Довжина", "width": "Ширина",
    "height": "Висота", "weight": "Вага", "sort_order": "Порядок",
}


def _is_integer(value: str, allow_negative: bool = False) -> bool:
    pattern = r"-?\d{1,7}" if allow_negative else r"\d{1,7}"
    return not value or re.fullmatch(pattern, value.strip()) is not None


def find_error(form, endpoint: str, product_id: int | None) -> str | None:
    for field, value in form.items():
        if field in NUMBER_FIELDS and not _is_integer(value):
            return f"{NUMBER_FIELDS[field]}: введіть ціле невід'ємне число"
        # надбавка за колір може бути від'ємною
        if field.startswith(("color_modifier_", "price_modifier")) and not _is_integer(value, True):
            return "Надбавка за колір має бути цілим числом"

    if endpoint == "admin.product_edit":
        sku = form.get("sku", "").strip()
        if not sku or not form.get("name", "").strip():
            return "Артикул і назва обов'язкові"
        other = Product.query.filter_by(sku=sku).first()
        if other and other.id != product_id:
            return f"Артикул {sku} вже використовується"

    if endpoint in ("admin.composition_new", "admin.composition_edit"):
        if not form.get("title", "").strip():
            return "Введіть назву композиції"
    return None


@bp.before_request
def validate_admin_form():
    if request.method != "POST" or not request.form:
        return None
    error = find_error(request.form, request.endpoint, (request.view_args or {}).get("product_id"))
    if not error:
        return None
    flash(error, "danger")
    return redirect(request.referrer or url_for("admin.admin_index"))
