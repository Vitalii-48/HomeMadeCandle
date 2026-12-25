# blueprints/admin/products.py
from sqlalchemy import select, update, func
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from extensions import db
from models import Product, Color, ProductImage, OrderItem, ColorPalette
from services.images import save_image, delete_images
from . import bp


# ─────────────────────────────────────────────
# Список товарів
# ─────────────────────────────────────────────
@bp.route("/products")
@login_required
def product_list():
    products = db.session.scalars(
        select(Product).order_by(Product.name)
    ).all()
    return render_template("admin/product_list.html", products=products)


# ─────────────────────────────────────────────
# Створення / редагування товару
# ─────────────────────────────────────────────
@bp.route("/products/edit", methods=["GET", "POST"])
@bp.route("/products/edit/<int:product_id>", methods=["GET", "POST"])
@login_required
def product_edit(product_id=None):
    product = db.session.get(Product, product_id) if product_id else None

    if request.method == "POST":
        is_new = product is None
        if is_new:
            product = Product()
            db.session.add(product)

        # Основні поля товару
        product.sku         = request.form.get("sku")
        product.name        = request.form.get("name")
        product.description = request.form.get("description")
        product.wax_type    = request.form.get("wax_type")
        product.category    = request.form.get("category")
        product.length      = int(request.form.get("length")  or 0)
        product.width       = int(request.form.get("width")   or 0)
        product.height      = int(request.form.get("height")  or 0)
        product.weight      = int(request.form.get("weight")  or 0)
        product.price       = int(request.form.get("price")   or 0)
        product.is_active   = "is_active" in request.form

        db.session.flush()  # Отримуємо product.id до commit

        # Оновлення кольорів товару
        color_ids   = request.form.getlist("color_id[]")
        color_names = request.form.getlist("color_name[]")
        color_hexes = request.form.getlist("color_hex[]")

        for i, cid in enumerate(color_ids):
            name     = color_names[i] if i < len(color_names) else ""
            hex_     = color_hexes[i] if i < len(color_hexes) else "#ffffff"
            modifier = int(request.form.get(f"color_modifier_{i}") or 0)

            if cid in ("new", "", "None"):
                db.session.add(Color(
                    product_id=product.id,
                    color_name=name,
                    color_hex=hex_,
                    price_modifier=modifier,
                    is_default=False,
                ))
            else:
                color = db.session.get(Color, int(cid))
                if color:
                    color.color_name     = name
                    color.color_hex      = hex_
                    color.price_modifier = modifier

        # Копіюємо палітру як дефолтні кольори тільки для нового товару без кольорів
        if is_new and not color_ids:
            palette = db.session.scalars(
                select(ColorPalette).order_by(
                    ColorPalette.is_default.desc(), ColorPalette.sort_order
                )
            ).all()
            for p in palette:
                db.session.add(Color(
                    product_id=product.id,
                    color_name=p.color_name,
                    color_hex=p.color_hex,
                    is_default=p.is_default,
                    price_modifier=p.price_modifier,
                ))

        # Збереження завантажених зображень
        files = request.files.getlist("images[]")
        max_order = db.session.scalar(
            select(func.max(ProductImage.sort_order))
            .where(ProductImage.product_id == product.id)
        )
        max_order = -1 if max_order is None else max_order

        for i, file in enumerate(files):
            if file and file.filename:
                try:
                    filename, preview = save_image(file)
                    db.session.add(ProductImage(
                        product_id=product.id,
                        filename=filename,
                        preview_filename=preview,
                        sort_order=max_order + 1 + i
                    ))
                except Exception as e:
                    flash(f"Помилка завантаження {file.filename}: {e}")

        db.session.commit()
        flash("Дані збережено!")
        return redirect(url_for("admin.product_edit", product_id=product.id))

    # GET: підготовка даних для форми
    if product:
        colors = db.session.scalars(
            select(Color)
            .where(Color.product_id == product.id)
            .order_by(Color.is_default.desc(), Color.id)
        ).all()
        suggested_sku = product.sku
    else:
        # Для нового товару показуємо палітру як дефолтні кольори
        palette = db.session.scalars(
            select(ColorPalette).order_by(
                ColorPalette.is_default.desc(), ColorPalette.sort_order
            )
        ).all()
        colors = [
            Color(color_name=p.color_name, color_hex=p.color_hex, price_modifier=p.price_modifier)
            for p in palette
        ]
        suggested_sku = Product.get_next_sku()

    images = db.session.scalars(
        select(ProductImage)
        .where(ProductImage.product_id == product.id)
        .order_by(ProductImage.sort_order)
    ).all() if product else []

    return render_template(
        "admin/product_form.html",
        product=product, colors=colors, images=images, suggested_sku=suggested_sku
    )


# ─────────────────────────────────────────────
# Додавання зображень до існуючого товару
# ─────────────────────────────────────────────
@bp.route("/products/<int:product_id>/images/add", methods=["POST"])
@login_required
def image_add(product_id):
    files = request.files.getlist("images[]")
    max_order = db.session.scalar(
        select(func.max(ProductImage.sort_order))
        .where(ProductImage.product_id == product_id)
    )
    max_order = -1 if max_order is None else max_order

    saved = 0
    for i, file in enumerate(files):
        if file and file.filename:
            try:
                filename, preview = save_image(file)
                db.session.add(ProductImage(
                    product_id=product_id,
                    filename=filename,
                    preview_filename=preview,
                    sort_order=max_order + 1 + i
                ))
                saved += 1
            except Exception as e:
                flash(f"Помилка завантаження {file.filename}: {e}")

    if saved:
        db.session.commit()
        flash(f"Додано {saved} фото.")
    return redirect(url_for("admin.product_edit", product_id=product_id))


# ─────────────────────────────────────────────
# API: видалення кольору (без перезавантаження)
# ─────────────────────────────────────────────
@bp.route("/colors/<int:color_id>/delete", methods=["POST"])
@login_required
def color_delete(color_id):
    c = db.get_or_404(Color, color_id)
    db.session.delete(c)
    db.session.commit()
    return jsonify({"status": "success"})


# ─────────────────────────────────────────────
# API: видалення зображення (без перезавантаження)
# ─────────────────────────────────────────────
@bp.route("/images/<int:image_id>/delete", methods=["POST"])
@login_required
def image_delete(image_id):
    img = db.get_or_404(ProductImage, image_id)
    delete_images([img.filename, img.preview_filename])
    db.session.delete(img)
    db.session.commit()
    return jsonify({"status": "success"})


# ─────────────────────────────────────────────
# Видалення товару
# ─────────────────────────────────────────────
@bp.route("/products/<int:product_id>/delete", methods=["POST"])
@login_required
def product_delete(product_id):
    product = db.get_or_404(Product, product_id)

    # Знаходимо всі кольори цього продукту
    colors = db.session.scalars(
        select(Color).where(Color.product_id == product.id)
    ).all()
    color_ids = [c.id for c in colors]

    # Обнуляємо color_id в замовленнях які містять ці кольори
    if color_ids:
        db.session.execute(
            OrderItem.__table__.update()
            .where(OrderItem.color_id.in_(color_ids))
            .values(color_id=None)
        )

    # Видаляємо файли зображень з диску, потім записи з БД
    images = db.session.scalars(
        select(ProductImage).where(ProductImage.product_id == product.id)
    ).all()
    for img in images:
        delete_images([img.filename, img.preview_filename])
        db.session.delete(img)

    # Видаляємо кольори товару
    for color in colors:  # colors вже є зверху
        db.session.delete(color)

    db.session.delete(product)
    db.session.commit()
    flash("Продукт успішно видалено!")
    return redirect(url_for("admin.product_list"))


# ─────────────────────────────────────────────
# API: збереження порядку зображень після drag & drop
# ─────────────────────────────────────────────
@bp.route("/images/reorder", methods=["POST"])
@login_required
def images_reorder():
    order = request.get_json().get("order", [])
    for i, image_id in enumerate(order):
        db.session.execute(
            update(ProductImage)
            .where(ProductImage.id == int(image_id))
            .values(sort_order=i)
        )
    db.session.commit()
    return jsonify({"ok": True})
