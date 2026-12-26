from flask import Blueprint

bp = Blueprint("shop", __name__, template_folder="templates")

from . import routes, telegram_routes
