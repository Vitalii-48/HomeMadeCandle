from datetime import datetime, timezone
from flask_login import UserMixin
from extensions import db


class Product(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    wax_type = db.Column(db.String(64))
    category = db.Column(db.String(64))

    length = db.Column(db.Integer)
    width = db.Column(db.Integer)
    height = db.Column(db.Integer)
    weight = db.Column(db.Integer)

    price = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)

    colors = db.relationship(
        "Color",
        backref="product",
        order_by="Color.is_default.desc(), Color.id",
        cascade="all, delete-orphan",
        lazy="select",
    )

    images = db.relationship(
        "ProductImage",
        backref="product",
        order_by="ProductImage.sort_order",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self):
        return f"<Product id={self.id} sku={self.sku} name={self.name!r}>"

    @staticmethod
    def get_next_sku():
        existing_skus = db.session.query(Product.sku).all()
        used = set()
        for (sku,) in existing_skus:
            try:
                used.add(int(sku))
            except (ValueError, TypeError):
                continue

        for i in range(1, len(used) + 2):
            if i not in used:
                return i
        return None


class Color(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    color_name = db.Column(db.String(64), nullable=False)
    color_hex = db.Column(db.String(7), nullable=False)
    is_default = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)
    price_modifier = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<Color id={self.id} name={self.color_name!r} hex={self.color_hex}>"

    def to_dict(self):
        return {
            "id": self.id,
            "color_name": self.color_name,
            "color_hex": self.color_hex,
            "is_default": self.is_default,
            "price_modifier": self.price_modifier,
        }


class ProductImage(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    preview_filename = db.Column(db.String(255))
    alt_text = db.Column(db.String(120))
    sort_order = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<ProductImage id={self.id} file={self.filename!r}>"


class Order(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    # True when confirmed by Telegram or manually by the admin
    phone_verified = db.Column(db.Boolean, nullable=False, default=False,
                               server_default=db.false())
    order_number = db.Column(db.String(20), unique=True, nullable=True, index=True)
    customer_name = db.Column(db.String(120))
    phone = db.Column(db.String(32))
    contact_method = db.Column(db.String(32))
    comment = db.Column(db.Text)
    total_amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(32), default="new")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    delivery_type = db.Column(db.String(32))
    np_city_name = db.Column(db.String(120))
    np_warehouse = db.Column(db.String(255))

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order id={self.id} number={self.order_number!r} status={self.status!r}>"


class OrderItem(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=True)
    color_id = db.Column(db.Integer, db.ForeignKey("color.id"), nullable=True)
    composition_id = db.Column(db.Integer, db.ForeignKey("composition.id"), nullable=True)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Integer, default=0)

    product = db.relationship("Product", backref="order_items")
    color = db.relationship("Color", backref="order_items")
    composition = db.relationship("Composition", backref="order_items")

    def __repr__(self):
        return f"<OrderItem id={self.id} order_id={self.order_id} qty={self.quantity}>"


class Composition(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    images = db.relationship(
        "CompositionImage",
        backref="composition",
        order_by="CompositionImage.sort_order",
        cascade="all, delete-orphan",
        lazy="select",
    )

    @property
    def image(self) -> str | None:
        return self.images[0].filename if self.images else None

    def __repr__(self):
        return f"<Composition id={self.id} title={self.title!r}>"


class CompositionImage(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    composition_id = db.Column(db.Integer, db.ForeignKey("composition.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    preview_filename = db.Column(db.String(255))
    alt_text = db.Column(db.String(120))
    sort_order = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<CompositionImage id={self.id} file={self.filename!r}>"


class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f"<User id={self.id} email={self.email!r}>"


class ColorPalette(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    color_name = db.Column(db.String(64), nullable=False)
    color_hex = db.Column(db.String(7), nullable=False)
    is_default = db.Column(db.Boolean, default=False)
    price_modifier = db.Column(db.Integer, default=0)
    sort_order = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<ColorPalette id={self.id} name={self.color_name!r}>"

    def to_dict(self):
        return {
            "id": self.id,
            "color_name": self.color_name,
            "color_hex": self.color_hex,
            "is_default": self.is_default,
            "price_modifier": self.price_modifier,
        }


class PhoneVerification(db.Model):

    token = db.Column(db.String(32), primary_key=True)
    chat_id = db.Column(db.BigInteger)
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, nullable=False)
