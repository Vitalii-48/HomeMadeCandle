# services/orders.py
# Бізнес-логіка замовлень: без request, session і render_template
from datetime import date

from flask import current_app

from extensions import db
from models import Color, Composition, Order, OrderItem, Product

ORDER_FIELDS = (
    "phone", "contact_method", "comment",
    "delivery_type", "np_city_name", "np_warehouse",
)


def generate_order_number() -> str:
    """Номер у форматі YYYYMMDD-XXXX."""
    prefix = date.today().strftime("%Y%m%d")
    last = db.session.query(db.func.max(Order.order_number)).filter(
        Order.order_number.like(f"{prefix}-%")
    ).scalar()
    number = int(last.split("-")[1]) if last else 0
    return f"{prefix}-{number + 1:04d}"


def _build_item(entry: dict) -> OrderItem | None:
    """Перетворює позицію кошика на OrderItem. None, якщо товару вже немає."""
    common = {"quantity": entry["quantity"], "unit_price": entry["unit_price"]}

    if entry.get("product_id"):
        product = db.session.get(Product, entry["product_id"])
        if not product:
            return None
        color_id = entry.get("color_id")
        color = db.session.get(Color, color_id) if color_id else None
        return OrderItem(
            product_id=product.id, color_id=color.id if color else None, **common
        )

    composition = db.session.get(Composition, entry.get("composition_id"))
    if not composition:
        return None
    return OrderItem(composition_id=composition.id, **common)


def create_order(data, cart: list, phone_verified: bool = False) -> Order:
    """Створює та зберігає замовлення з даних форми і кошика."""
    order = Order(
        order_number=generate_order_number(),
        customer_name=data.get("name"),
        status="new",
        phone_verified=phone_verified,
        **{field: data.get(field) for field in ORDER_FIELDS},
    )
    db.session.add(order)
    order.items = [item for entry in cart if (item := _build_item(entry))]
    order.total_amount = sum(i.unit_price * i.quantity for i in order.items)
    db.session.commit()
    current_app.logger.info("Створено замовлення %s", order.order_number)
    return order
