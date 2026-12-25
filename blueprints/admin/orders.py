# blueprints/admin/orders.py
from sqlalchemy import select
from flask import render_template, redirect, url_for, flash
from flask_login import login_required
from extensions import db
from models import Order
from . import bp


# ─────────────────────────────────────────────
# Список замовлень
# ─────────────────────────────────────────────
@bp.route("/orders")
@login_required
def order_list():
    orders = db.session.scalars(
        select(Order).order_by(Order.created_at.desc())
    ).all()
    return render_template("admin/order_list.html", orders=orders)


# ─────────────────────────────────────────────
# Позначення замовлення як "Відправлене"
# ─────────────────────────────────────────────
@bp.route("/orders/<int:order_id>/mark_sent", methods=["POST"])
@login_required
def order_mark_sent(order_id):
    order = db.get_or_404(Order, order_id)
    order.status = "sent"
    db.session.commit()
    flash(f"Замовлення #{order.order_number} позначено як відправлене.")
    return redirect(url_for("admin.order_list"))


# ─────────────────────────────────────────────
# Видалення замовлення
# ─────────────────────────────────────────────
@bp.route("/orders/<int:order_id>/delete", methods=["POST"])
@login_required
def order_delete(order_id):
    order = db.get_or_404(Order, order_id)
    db.session.delete(order)
    db.session.commit()
    flash(f"Замовлення #{order.order_number} видалено.")
    return redirect(url_for("admin.order_list"))
