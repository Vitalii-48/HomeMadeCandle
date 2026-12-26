from flask import Flask
from config import Config
from datetime import datetime
from extensions import db, migrate, login_manager, csrf
from models import User
import click
import logging
from flask import render_template
from services.telegram_verify import delete_webhook, run_polling, set_webhook
from werkzeug.security import generate_password_hash
from blueprints.public import bp as public_bp
from blueprints.shop import bp as shop_bp
from blueprints.admin import bp as admin_bp
from services.images import get_image_url
from services.cart import CartService


def create_app(config_class=Config):
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY") or not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("Заповніть HMC_SECRET_KEY та HMC_DATABASE_URL у файлі .env")

    _register_extensions(app)
    _register_blueprints(app)
    _register_jinja_globals(app)
    _register_routes(app)
    _register_commands(app)
    _register_error_handlers(app)

    return app


def _register_extensions(app):
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)


def _register_blueprints(app):
    app.register_blueprint(public_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp)


def _register_jinja_globals(app):
    app.jinja_env.globals["get_image_url"] = get_image_url
    app.jinja_env.globals["now"] = datetime.now

    @app.context_processor
    def inject_cart_count():
        return {
            "cart_count": CartService.count()
        }

def _register_error_handlers(app):

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def _register_commands(app):

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(email, password):
        """Create an admin or change the password of an existing one."""
        user = User.query.filter_by(email=email).first() or User(email=email)
        user.password_hash = generate_password_hash(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Адміністратор {email} готовий.")


    @app.cli.command("telegram-bot")
    def telegram_bot():
        """Run the bot with polling (local development)."""
        run_polling()


    @app.cli.command("set-webhook")
    @click.argument("site_url")
    def set_webhook_command(site_url):
        """Connect the bot to the site: flask set-webhook https://..."""
        if not app.config.get("TELEGRAM_WEBHOOK_SECRET"):
            raise click.ClickException("Додайте TELEGRAM_WEBHOOK_SECRET у .env")
        set_webhook(site_url)
        click.echo("Webhook увімкнено.")

    @app.cli.command("delete-webhook")
    def delete_webhook_command():
        """Disable the webhook."""
        delete_webhook()
        click.echo("Webhook вимкнено.")


def _register_routes(app):

    @app.route("/health")
    def health():
        return "OK", 200


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
