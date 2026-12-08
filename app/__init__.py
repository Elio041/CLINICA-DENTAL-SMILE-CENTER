from flask import Flask, render_template
from config import Config
from app.extensiones import db, migrate, login_manager


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    from app import modelos  # para que Flask-Migrate vea las tablas

    from app.auth.rutas import auth
    from app.principal.rutas import principal

    app.register_blueprint(auth)
    app.register_blueprint(principal)

    from app.comandos import registrar_comandos
    registrar_comandos(app)

    from app.pacientes.rutas import pacientes
    app.register_blueprint(pacientes)

    from app.especialidades.rutas import especialidades
    from app.tratamientos.rutas import tratamientos
    app.register_blueprint(especialidades)
    app.register_blueprint(tratamientos)

    from app.usuarios.rutas import usuarios
    app.register_blueprint(usuarios)

    from app.odontologos.rutas import odontologos
    app.register_blueprint(odontologos)

    @app.errorhandler(403)
    def prohibido(error):
        return render_template("403.html"), 403

    
    return app

    #@app.route("/")
    #def inicio():
    #    return "Clínica Smile Center funcionando"

    #return app