from flask import Blueprint, render_template
from app.modelos import Tratamiento, Odontologo

publico = Blueprint("publico", __name__)


@publico.route("/")
def inicio():
    """Página principal, se ve sin iniciar sesión."""
    return render_template(
        "publico/inicio.html",
        tratamientos=Tratamiento.query.order_by(Tratamiento.nombre).all(),
        odontologos=Odontologo.query.order_by(Odontologo.apellidos).all())
