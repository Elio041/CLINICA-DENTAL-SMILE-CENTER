from flask import Flask
from config import Config
from app.extensiones import db, migrate, login_manager


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    from app import modelos  # para que Flask-Migrate vea las tablas

    @app.route("/")
    def inicio():
        return "Clínica Smile Center funcionando"

    return app