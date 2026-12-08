from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.modelos import Usuario

auth = Blueprint("auth", __name__)


@auth.route("/", methods=["GET", "POST"])
@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("principal.inicio"))

    if request.method == "POST":
        correo = request.form["correo"].strip().lower()
        contrasena = request.form["contrasena"]
        usuario = Usuario.query.filter_by(correo=correo).first()

        if usuario and usuario.estado and usuario.revisar_contrasena(contrasena):
            login_user(usuario)
            return redirect(url_for("principal.inicio"))
        flash("Correo o contraseña incorrectos.", "danger")

    return render_template("login.html")


@auth.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))