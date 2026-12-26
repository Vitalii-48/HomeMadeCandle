# services/cart.py
# Сесійний кошик покупця.
# Дані зберігаються у Flask-сесії (підписаний cookie) — серверна БД не потрібна.
# Кошик — список словників двох типів:
#   {"product_id": int, "color_id": int|None, "quantity": int, "unit_price": int}
#   {"composition_id": int, "quantity": int, "unit_price": int}

from flask import session

from extensions import db
from models import Color, Composition, Product


def price_with_color(product: Product, color: Color | None) -> int:
    """Ціна товару з урахуванням надбавки за колір (у відсотках)."""
    modifier = color.price_modifier if color else 0
    return round(product.price * (1 + modifier / 100))


class CartService:
    KEY = "cart"  # ключ у Flask-сесії

    @classmethod
    def get(cls) -> list:
        """Повертає поточний вміст кошика (порожній список якщо кошик відсутній)."""
        return session.get(cls.KEY, [])

    @classmethod
    def set(cls, cart: list) -> None:
        """Зберігає кошик у сесію та позначає сесію як змінену."""
        session[cls.KEY] = cart
        session.modified = True  # явно сигналізуємо Flask про зміну

    @classmethod
    def add_product(cls, product_id: int, color_id: int | None, quantity: int, unit_price: int) -> None:
        """
        Додає товар до кошика.
        Якщо товар з таким самим product_id + color_id вже є — збільшує кількість.
        """
        cart = cls.get()
        for item in cart:
            if item.get("product_id") == product_id and item.get("color_id") == color_id:
                item["quantity"] += quantity
                cls.set(cart)
                return
        cart.append({
            "product_id": product_id,
            "color_id": color_id,
            "quantity": quantity,
            "unit_price": unit_price,
        })
        cls.set(cart)

    @classmethod
    def add_composition(cls, composition_id: int, quantity: int, unit_price: int) -> None:
        """
        Додає композицію до кошика.
        Якщо та сама composition_id вже є — збільшує кількість.
        """
        cart = cls.get()
        for item in cart:
            if item.get("composition_id") == composition_id:
                item["quantity"] += quantity
                cls.set(cart)
                return
        cart.append({
            "composition_id": composition_id,
            "quantity": quantity,
            "unit_price": unit_price,
        })
        cls.set(cart)

    @classmethod
    def update_quantity(cls, index: int, quantity: int) -> None:
        """
        Оновлює кількість позиції за індексом.
        Мінімальна кількість — 1 (не дозволяємо обнулити через цей метод).
        """
        cart = cls.get()
        if 0 <= index < len(cart):
            cart[index]["quantity"] = max(1, int(quantity))
            cls.set(cart)

    @classmethod
    def remove(cls, index: int) -> None:
        """Видаляє позицію з кошика за індексом."""
        cart = cls.get()
        if 0 <= index < len(cart):
            cart.pop(index)
            cls.set(cart)

    @classmethod
    def clear(cls) -> None:
        """Очищає кошик (викликається після успішного оформлення замовлення)."""
        cls.set([])

    @classmethod
    def count(cls) -> int:
        """Повертає загальну кількість одиниць товарів у кошику (для бейджа в навбарі)."""
        return sum(item.get("quantity", 0) for item in cls.get())

    @classmethod
    def get_items(cls) -> tuple[list, int]:
        """Позиції кошика з об'єктами з бази та загальна сума."""
        items = []
        for index, entry in enumerate(cls.get()):
            item = {"index": index, "quantity": entry["quantity"],
                    "unit_price": entry["unit_price"]}
            if entry.get("product_id"):
                product = db.session.get(Product, entry["product_id"])
                if not product:
                    continue
                color_id = entry.get("color_id")
                item["product"] = product
                item["color"] = db.session.get(Color, color_id) if color_id else None
                images = product.images
            else:
                composition = db.session.get(Composition, entry.get("composition_id"))
                if not composition:
                    continue
                item["composition"] = composition
                images = composition.images
            item["cover"] = images[0] if images else None
            item["subtotal"] = item["unit_price"] * item["quantity"]
            items.append(item)
        return items, sum(item["subtotal"] for item in items)
