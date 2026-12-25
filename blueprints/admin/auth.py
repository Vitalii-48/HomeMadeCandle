# blueprints/admin/auth.py
from sqlalchemy import select
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, login_user, logout_user
from werkzeug.security import check_password_hash
from extensions import db
from models import User
from . import bp


# ─────────────────────────────────────────────
# Головна сторінка адмінки
# ─────────────────────────────────────────────
@bp.route("/")
@login_required
def admin_index():
    return render_template("admin/index.html")


# ─────────────────────────────────────────────
# Авторизація
# ─────────────────────────────────────────────
@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form.get("email")
        password = request.form.get("password")
        user = db.session.scalar(
            select(User).where(User.email == email)
        )
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for("admin.admin_index"))
        flash("Невірний логін або пароль")
    return render_template("admin/login.html")


# ─────────────────────────────────────────────
# Вихід із системи
# ─────────────────────────────────────────────
@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("admin.login"))
