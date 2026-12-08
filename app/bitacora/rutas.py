from datetime import datetime, time
from flask import Blueprint, render_template, request
from flask_login import login_required
from app.modelos import Bitacora, Usuario
from app.decoradores import rol_requerido

bitacora = Blueprint("bitacora", __name__, url_prefix="/bitacora")


def leer_fecha(texto):
    return datetime.strptime(texto, "%Y-%m-%d").date() if texto else None


@bitacora.route("/")
@login_required
@rol_requerido("Administrador")
def lista():
    id_usuario = request.args.get("usuario", type=int)
    desde = request.args.get("desde", "")
    hasta = request.args.get("hasta", "")
    numero = request.args.get("pagina", 1, type=int)

    consulta = Bitacora.query
    if id_usuario:
        consulta = consulta.filter(Bitacora.id_usuario == id_usuario)
    if desde:
        consulta = consulta.filter(Bitacora.fecha_hora >= datetime.combine(leer_fecha(desde), time.min))
    if hasta:
        consulta = consulta.filter(Bitacora.fecha_hora <= datetime.combine(leer_fecha(hasta), time.max))

    pagina = consulta.order_by(Bitacora.fecha_hora.desc()).paginate(page=numero, per_page=15, error_out=False)
    usuarios = Usuario.query.order_by(Usuario.nombre).all()
    return render_template("bitacora/lista.html", pagina=pagina, usuarios=usuarios,
                           id_usuario=id_usuario, desde=desde, hasta=hasta)