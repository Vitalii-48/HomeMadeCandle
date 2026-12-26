# blueprints/admin/compositions.py
from sqlalchemy import select
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required
from extensions import db
from models import Composition
from services.photos import delete_composition_photos, replace_composition_photo
from . import bp


# ─────────────────────────────────────────────
# Список композицій
# ─────────────────────────────────────────────
@bp.route("/compositions")
@login_required
def composition_list():
    compositions = db.session.scalars(
        select(Composition).order_by(Composition.created_at.desc())
    ).all()
    return render_template("admin/composition_list.html", compositions=compositions)


# ─────────────────────────────────────────────
# Створення композиції
# ─────────────────────────────────────────────
@bp.route("/compositions/new", methods=["GET", "POST"])
@login_required
def composition_new():
    if request.method == "POST":
        comp = Composition(
            title=request.form["title"],
            description=request.form.get("description"),
            is_active=bool(request.form.get("is_active")),
            price=int(request.form.get("price", 0))
        )
        db.session.add(comp)
        db.session.flush()

        error = replace_composition_photo(comp, request.files.get("image"))
        if error:
            flash(error)

        db.session.commit()
        return redirect(url_for("admin.composition_list"))
    return render_template("admin/composition_form.html", composition=None)


# ─────────────────────────────────────────────
# Редагування композиції
# ─────────────────────────────────────────────
@bp.route("/compositions/<int:comp_id>/edit", methods=["GET", "POST"])
@login_required
def composition_edit(comp_id):
    comp = db.get_or_404(Composition, comp_id)
    if request.method == "POST":
        comp.title       = request.form.get("title", comp.title)
        comp.description = request.form.get("description", comp.description)
        comp.is_active   = bool(request.form.get("is_active"))
        comp.price       = int(request.form.get("price", comp.price) or 0)

        error = replace_composition_photo(comp, request.files.get("image"))
        if error:
            flash(error)

        db.session.commit()
        return redirect(url_for("admin.composition_list"))
    return render_template("admin/composition_form.html", composition=comp)


# ─────────────────────────────────────────────
# Видалення композиції
# ─────────────────────────────────────────────
@bp.route("/compositions/<int:comp_id>/delete", methods=["POST"])
@login_required
def composition_delete(comp_id):
    comp = db.get_or_404(Composition, comp_id)
    delete_composition_photos(comp)
    db.session.delete(comp)
    db.session.commit()
    flash("Композицію успішно видалено!")
    return redirect(url_for("admin.composition_list"))
