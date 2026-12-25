# blueprints/admin/compositions.py
from sqlalchemy import select
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required
from extensions import db
from models import Composition, CompositionImage
from services.images import save_image, delete_images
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
            image=None,
            is_active=bool(request.form.get("is_active")),
            price=int(request.form.get("price", 0))
        )
        db.session.add(comp)
        db.session.flush()

        file = request.files.get("image")
        if file and file.filename:
            try:
                filename, preview = save_image(file)
                db.session.add(CompositionImage(
                    composition_id=comp.id,
                    filename=filename,
                    preview_filename=preview
                ))
                comp.image = filename
            except Exception as e:
                flash(f"Помилка завантаження: {e}")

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

        file = request.files.get("image")
        if file and file.filename:
            try:
                # спочатку зберігаємо нове фото, і лише потім видаляємо старі
                filename, preview = save_image(file)
                old_images = list(comp.images)
                delete_images([n for i in old_images for n in (i.filename, i.preview_filename)])
                for old in old_images:
                    db.session.delete(old)
                db.session.add(CompositionImage(
                    composition_id=comp.id,
                    filename=filename,
                    preview_filename=preview
                ))
                comp.image = filename
            except Exception as e:
                flash(f"Помилка завантаження: {e}")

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
    delete_images([n for i in comp.images for n in (i.filename, i.preview_filename)])
    db.session.delete(comp)
    db.session.commit()
    flash("Композицію успішно видалено!")
    return redirect(url_for("admin.composition_list"))
