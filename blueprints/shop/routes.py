# blueprints/shop/routes.py

from flask import render_template, request, redirect, url_for, jsonify, session, abort, current_app
from extensions import db
from models import Product, Color, Order, Composition
from services.cart import CartService, price_with_color
from services.orders import create_order
from services import verification
from services.nova_poshta import search_cities, get_warehouses
from services.telegram import send_order_notification
from . import bp

import re

PHONE_RE = re.compile(r"^\+?\d{10,13}$")
CONTACT_METHODS = {"phone", "viber", "telegram"}
DELIVERY_TYPES = {"nova_poshta", "pickup"}


def parse_quantity(value) -> int:
    """Кількість з запиту: ціле число від 1 до 99."""
    try:
        return min(99, max(1, int(value)))
    except (TypeError, ValueError):
        return 1


def validate_checkout(form) -> str | None:
    """Повертає текст помилки або None, якщо дані коректні."""
    if not form.get("name", "").strip():
        return "Введіть ім'я"
    if form.get("contact_method") not in CONTACT_METHODS:
        return "Оберіть спосіб зв'язку"
    if form.get("delivery_type") not in DELIVERY_TYPES:
        return "Оберіть спосіб доставки"
    if form.get("delivery_type") == "nova_poshta" and not (
        form.get("np_city_name") and form.get("np_warehouse")
    ):
        return "Оберіть місто та відділення Нової Пошти"
    return None


# ─────────────────────────────────────────────
# Допоміжна функція: ціна з урахуванням кольору
# price_modifier — відсоток надбавки (наприклад, 10 = +10% до базової ціни)
# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# СТОРІНКА КОШИКА
# ─────────────────────────────────────────────
@bp.route("/cart")
def cart():
    # Зберігаємо звідки прийшов користувач для кнопки "Повернутись"
    # після location.reload() referrer вказує на сам кошик — ігноруємо
    cart_url = url_for('shop.cart')
    referrer = request.referrer or ''
    if referrer and cart_url not in referrer:
        session['cart_back_url'] = referrer
    back_url = session.get('cart_back_url') or url_for('public.catalog')

    items, total = CartService.get_items()

    return render_template("shop/cart.html", items=items, total=total, back_url=back_url)


# ─────────────────────────────────────────────
# ДОДАВАННЯ ТОВАРУ АБО КОМПОЗИЦІЇ ДО КОШИКА
# ─────────────────────────────────────────────
@bp.route("/cart/add", methods=["POST"])
def cart_add():
    data           = request.get_json(silent=True) or {}
    product_id     = data.get("product_id")
    composition_id = data.get("composition_id")

    if product_id:
        product  = db.get_or_404(Product, product_id)
        color_id = data.get("color_id")
        color    = db.session.get(Color, color_id) if color_id else None
        if not product.is_active or (color and color.product_id != product.id):
            return jsonify({"ok": False, "error": "Товар недоступний"}), 400
        qty      = parse_quantity(data.get("quantity"))
        price    = price_with_color(product, color)
        CartService.add_product(product.id, color.id if color else None, qty, price)
        return jsonify({"ok": True, "cart_count": CartService.count()})

    if composition_id:
        composition = db.get_or_404(Composition, composition_id)
        if not composition.is_active:
            return jsonify({"ok": False, "error": "Композиція недоступна"}), 400
        qty         = parse_quantity(data.get("quantity"))
        CartService.add_composition(composition.id, qty, composition.price)
        return jsonify({"ok": True, "cart_count": CartService.count()})

    return jsonify({"ok": False, "error": "no item", "cart_count": CartService.count()})


# ─────────────────────────────────────────────
# ОНОВЛЕННЯ КІЛЬКОСТІ ПОЗИЦІЇ В КОШИКУ
# ─────────────────────────────────────────────
@bp.route("/cart/update/<int:index>", methods=["POST"])
def cart_update(index):
    qty = parse_quantity((request.get_json(silent=True) or {}).get("quantity"))
    CartService.update_quantity(index, qty)
    return jsonify({"ok": True})


# ─────────────────────────────────────────────
# ВИДАЛЕННЯ ПОЗИЦІЇ З КОШИКА
# ─────────────────────────────────────────────
@bp.route("/cart/remove/<int:index>", methods=["POST"])
def cart_remove(index):
    CartService.remove(index)
    return jsonify({"ok": True})


# ─────────────────────────────────────────────
# ОФОРМЛЕННЯ ЗАМОВЛЕННЯ
# ─────────────────────────────────────────────
def render_checkout(error: str | None = None):
    """Сторінка оформлення разом зі списком товарів із кошика."""
    items, total = CartService.get_items()
    return render_template("shop/checkout.html", error=error, items=items, total=total)


@bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    if request.method == "POST":
        form  = request.form
        cart  = CartService.get()
        phone = form.get("phone", "")

        # Перевіряємо що номер телефону верифіковано через OTP у цій сесії
        if not verification.is_confirmed(phone):
            return render_checkout("Підтвердіть номер телефону")

        # Якщо кошик порожній — повертаємо назад без створення замовлення
        if not cart:
            return redirect(url_for("shop.cart"))

        error = validate_checkout(form)
        if error:
            return render_checkout(error)

        # По-справжньому номер підтверджує лише Telegram, демо-код ні
        by_telegram = verification.confirmed_by_telegram()
        if (form["contact_method"] == "telegram" and not by_telegram
                and current_app.config.get("TELEGRAM_BOT_USERNAME")):
            return render_checkout("Підтвердіть номер через Telegram")

        order = create_order(form, cart, phone_verified=by_telegram)
        CartService.clear()
        session["last_order_id"] = order.id
        verification.reset()

        # Відправляємо повідомлення в Telegram після успішного збереження.
        # Помилка відправки не скасовує замовлення (обробляється всередині сервісу).
        send_order_notification(order)

        return redirect(url_for("shop.order_success", order_id=order.id))

    return render_checkout()


# ─────────────────────────────────────────────
# СТОРІНКА УСПІШНОГО ЗАМОВЛЕННЯ
# ─────────────────────────────────────────────
@bp.route("/order/success/<int:order_id>")
def order_success(order_id):
    # Чуже замовлення не можна переглянути, підставивши інший id в URL
    if session.get("last_order_id") != order_id:
        abort(404)
    order = db.get_or_404(Order, order_id)
    return render_template("shop/order_success.html", order=order)


# ─────────────────────────────────────────────
# OTP: ВІДПРАВКА КОДУ ВЕРИФІКАЦІЇ
# ─────────────────────────────────────────────
@bp.route("/verify/send", methods=["POST"])
def send_verification():
    phone = request.get_json().get("phone", "").strip()
    if not PHONE_RE.match(phone):
        return jsonify({"ok": False, "error": "Номер у форматі +380XXXXXXXXX"})
    code = verification.generate_code(phone)
    # ДЕМО: замість SMS віддаємо код у браузер, щоб показати його на сторінці
    return jsonify({"ok": True, "demo_code": code})


# ─────────────────────────────────────────────
# OTP: ПЕРЕВІРКА КОДУ ВЕРИФІКАЦІЇ
# Верифікований номер зберігається у сесії для checkout
# ─────────────────────────────────────────────
@bp.route("/verify/check", methods=["POST"])
def check_verification():
    data  = request.get_json()
    phone = data.get("phone", "")
    code  = data.get("code", "")
    if verification.check_code(phone, code):
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Невірний або прострочений код"})


# ─────────────────────────────────────────────
# НОВА ПОШТА: ПОШУК МІСТ
# Мінімум 2 символи для запиту (перевірка також у JS)
# ─────────────────────────────────────────────
@bp.route("/nova-poshta/cities")
def np_cities():
    query = request.args.get("q", "")
    if len(query) < 2:
        return jsonify([])
    return jsonify(search_cities(query))


# ─────────────────────────────────────────────
# НОВА ПОШТА: ВІДДІЛЕННЯ ЗА REF МІСТА
# ─────────────────────────────────────────────
@bp.route("/nova-poshta/warehouses")
def np_warehouses():
    city_ref = request.args.get("city_ref", "")
    if not city_ref:
        return jsonify([])
    return jsonify(get_warehouses(city_ref))