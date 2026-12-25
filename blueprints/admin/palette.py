# blueprints/admin/palette.py
from sqlalchemy import select, update
from flask import render_template, request, redirect, url_for
from flask_login import login_required
from extensions import db
from models import ColorPalette
from . import bp


# ─────────────────────────────────────────────
# Палітра кольорів — список
# ─────────────────────────────────────────────
@bp.route("/palette")
@login_required
def palette_list():
    palette = db.session.scalars(
        select(ColorPalette).order_by(ColorPalette.sort_order)
    ).all()
    return render_template("admin/palette.html", palette=palette)


# ─────────────────────────────────────────────
# Палітра кольорів — додавання
# ─────────────────────────────────────────────
@bp.route("/palette/add", methods=["POST"])
@login_required
def palette_add():
    is_default = "is_default" in request.form
    if is_default:
        # Скидаємо попередній дефолтний колір перед встановленням нового
        db.session.execute(
            update(ColorPalette).values(is_default=False)
        )
        db.session.flush()
    db.session.add(ColorPalette(
        color_name=request.form["color_name"],
        color_hex=request.form["color_hex"],
        price_modifier=int(request.form.get("price_modifier") or 0),
        is_default=is_default,
        sort_order=int(request.form.get("sort_order") or 0)
    ))
    db.session.commit()
    return redirect(url_for("admin.palette_list"))


# ─────────────────────────────────────────────
# Палітра кольорів — видалення
# ─────────────────────────────────────────────
@bp.route("/palette/<int:color_id>/delete", methods=["POST"])
@login_required
def palette_delete(color_id):
    c = db.get_or_404(ColorPalette, color_id)
    db.session.delete(c)
    db.session.commit()
    return redirect(url_for("admin.palette_list"))
