# blueprints/admin/auth.py
import time

from sqlalchemy import select
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, login_user, logout_user
from werkzeug.security import check_password_hash
from extensions import db
from models import User
from . import bp

MAX_ATTEMPTS = 5
LOCK_SECONDS = 15 * 60
# email -> час невдалих спроб. Живе в пам'яті: достатньо для одного worker
failed_logins: dict[str, list[float]] = {}


def _recent_failures(email: str) -> list[float]:
    now = time.time()
    return [t for t in failed_logins.get(email, []) if now - t < LOCK_SECONDS]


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
        password = request.form.get("password", "")
        key = (email or "").strip().lower()
        failures = _recent_failures(key)
        if len(failures) >= MAX_ATTEMPTS:
            flash("Забагато спроб. Спробуйте через 15 хвилин.")
            return render_template("admin/login.html"), 429
        user = db.session.scalar(
            select(User).where(User.email == email)
        )
        if user and check_password_hash(user.password_hash, password):
            failed_logins.pop(key, None)
            login_user(user)
            return redirect(url_for("admin.admin_index"))
        failed_logins[key] = failures + [time.time()]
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
