from sqlalchemy import select
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required
from extensions import db
from models import Order
from . import bp


@bp.route("/orders")
@login_required
def order_list():
    status = request.args.get("status", "")
    query = select(Order).order_by(Order.created_at.desc())
    if status in ("new", "sent"):
        query = query.where(Order.status == status)
    else:
        status = ""
    orders = db.session.scalars(query).all()
    return render_template("admin/order_list.html", orders=orders, status=status)


@bp.route("/orders/<int:order_id>/confirm_phone", methods=["POST"])
@login_required
def order_confirm_phone(order_id):
    order = db.get_or_404(Order, order_id)
    order.phone_verified = True
    db.session.commit()
    flash(f"Номер у замовленні #{order.order_number} підтверджено.")
    return redirect(request.referrer or url_for("admin.order_list"))


@bp.route("/orders/<int:order_id>/mark_sent", methods=["POST"])
@login_required
def order_mark_sent(order_id):
    order = db.get_or_404(Order, order_id)
    order.status = "sent"
    db.session.commit()
    flash(f"Замовлення #{order.order_number} позначено як відправлене.")
    return redirect(url_for("admin.order_list"))


@bp.route("/orders/<int:order_id>/delete", methods=["POST"])
@login_required
def order_delete(order_id):
    order = db.get_or_404(Order, order_id)
    db.session.delete(order)
    db.session.commit()
    flash(f"Замовлення #{order.order_number} видалено.")
    return redirect(url_for("admin.order_list"))
