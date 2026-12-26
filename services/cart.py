from flask import session

from extensions import db
from models import Color, Composition, Product


def price_with_color(product: Product, color: Color | None) -> int:
    modifier = color.price_modifier if color else 0
    return round(product.price * (1 + modifier / 100))


class CartService:
    KEY = "cart"

    @classmethod
    def get(cls) -> list:
        return session.get(cls.KEY, [])

    @classmethod
    def set(cls, cart: list) -> None:
        session[cls.KEY] = cart
        session.modified = True

    @classmethod
    def add_product(cls, product_id: int, color_id: int | None, quantity: int, unit_price: int) -> None:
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
        cart = cls.get()
        if 0 <= index < len(cart):
            cart[index]["quantity"] = max(1, int(quantity))
            cls.set(cart)

    @classmethod
    def remove(cls, index: int) -> None:
        cart = cls.get()
        if 0 <= index < len(cart):
            cart.pop(index)
            cls.set(cart)

    @classmethod
    def clear(cls) -> None:
        cls.set([])

    @classmethod
    def count(cls) -> int:
        return sum(item.get("quantity", 0) for item in cls.get())

    @classmethod
    def get_items(cls) -> tuple[list, int]:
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
