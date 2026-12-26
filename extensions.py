from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf import CSRFProtect

db = SQLAlchemy()

migrate = Migrate()

csrf = CSRFProtect()

login_manager = LoginManager()

login_manager.login_view = "admin.login"

login_manager.login_message = "Будь ласка, увійдіть для доступу до цієї сторінки."
login_manager.login_message_category = "warning"

from models import User


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
