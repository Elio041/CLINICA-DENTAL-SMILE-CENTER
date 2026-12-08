from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.extensiones import db
from app.modelos import Cita, DetalleCita, Paciente, Odontologo, Tratamiento, Horario
from app.decoradores import rol_requerido
from app.utilidades import registrar

citas = Blueprint("citas", __name__, url_prefix="/citas")
ROLES = ("Administrador", "Recepcionista")
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
ESTADOS = ["pendiente", "cancelada"]  # los que se pueden elegir al editar
ESTADOS_FILTRO = ["pendiente", "atendida", "cancelada"]


def datos_vacios():
    return {"id_paciente": None, "id_odontologo": None,
            "fecha": date.today().strftime("%Y-%m-%d"), "hora": "",
            "tratamientos": [], "estado": "pendiente"}


def datos_de_la_cita(cita):
    return {"id_paciente": cita.id_paciente, "id_odontologo": cita.id_odontologo,
            "fecha": cita.fecha.strftime("%Y-%m-%d"), "hora": cita.hora.strftime("%H:%M"),
            "tratamientos": [d.id_tratamiento for d in cita.detalles],
            "estado": cita.estado}


def datos_del_formulario():
    return {"id_paciente": request.form.get("id_paciente", type=int),
            "id_odontologo": request.form.get("id_odontologo", type=int),
            "fecha": request.form.get("fecha", ""),
            "hora": request.form.get("hora", ""),
            "tratamientos": request.form.getlist("tratamientos", type=int),
            "estado": request.form.get("estado", "pendiente")}


def validar(datos, cita=None):
    """Devuelve el mensaje de error, o None si todo está bien."""
    if not (datos["id_paciente"] and datos["id_odontologo"] and datos["fecha"] and datos["hora"]):
        return "Completa todos los datos de la cita."
    if not datos["tratamientos"]:
        return "Elige al menos un tratamiento."

    # una cita que se guarda como cancelada no se vuelve a validar
    if datos["estado"] == "cancelada":
        return None

    fecha = datetime.strptime(datos["fecha"], "%Y-%m-%d").date()
    hora = datetime.strptime(datos["hora"], "%H:%M").time()

    if cita is None and datetime.combine(fecha, hora) < datetime.now():
        return "No se puede agendar una cita en el pasado."

    # la hora debe estar dentro de un horario del odontólogo ese día
    dia = DIAS[fecha.weekday()]
    horarios = Horario.query.filter_by(id_odontologo=datos["id_odontologo"], dia_semana=dia).all()
    if not any(h.hora_inicio <= hora < h.hora_fin for h in horarios):
        return f"El odontólogo no atiende el día {dia.lower()} a esa hora. Revisa sus horarios abajo."

    mismas = Cita.query.filter_by(fecha=fecha, hora=hora)
    if cita is not None:
        mismas = mismas.filter(Cita.id_cita != cita.id_cita)

    ocupada = mismas.filter_by(id_odontologo=datos["id_odontologo"]).first()
    if ocupada:
        if ocupada.estado == "cancelada":
            return "Ese horario tiene una cita cancelada. Edítala para volver a usarlo."
        return "El odontólogo ya tiene una cita a esa fecha y hora."

    if mismas.filter(Cita.id_paciente == datos["id_paciente"], Cita.estado != "cancelada").first():
        return "El paciente ya tiene otra cita a esa misma fecha y hora."
    return None


def guardar(cita, datos):
    """Pasa los datos validados a la cita y arma sus tratamientos."""
    cita.id_paciente = datos["id_paciente"]
    cita.id_odontologo = datos["id_odontologo"]
    cita.fecha = datetime.strptime(datos["fecha"], "%Y-%m-%d").date()
    cita.hora = datetime.strptime(datos["hora"], "%H:%M").time()
    cita.estado = datos["estado"] if datos["estado"] in ESTADOS else "pendiente"

    # los tratamientos que ya estaban conservan su precio; los nuevos toman el precio actual
    for detalle in list(cita.detalles):
        if detalle.id_tratamiento not in datos["tratamientos"]:
            cita.detalles.remove(detalle)
    ya_estan = [d.id_tratamiento for d in cita.detalles]
    for id_tratamiento in datos["tratamientos"]:
        if id_tratamiento not in ya_estan:
            tratamiento = db.session.get(Tratamiento, id_tratamiento)
            cita.detalles.append(DetalleCita(tratamiento=tratamiento,
                                             precio_aplicado=tratamiento.precio))


def mostrar_formulario(datos, editando):
    return render_template(
        "citas/formulario.html", datos=datos, editando=editando, estados=ESTADOS,
        pacientes=Paciente.query.order_by(Paciente.apellidos).all(),
        odontologos=Odontologo.query.order_by(Odontologo.apellidos).all(),
        tratamientos=Tratamiento.query.order_by(Tratamiento.nombre).all())


@citas.route("/")
@login_required
def lista():
    rol = current_user.rol.nombre_rol
    buscar = request.args.get("q", "").strip()
    fecha = request.args.get("fecha", "")
    estado = request.args.get("estado", "")
    id_odontologo = request.args.get("odontologo", type=int)
    numero = request.args.get("pagina", 1, type=int)

    consulta = Cita.query.join(Paciente)
    odontologos = []
    if rol == "Odontologo":
        # el odontólogo solo ve sus propias citas
        propio = current_user.odontologo
        consulta = consulta.filter(Cita.id_odontologo == (propio.id_odontologo if propio else 0))
    else:
        odontologos = Odontologo.query.order_by(Odontologo.apellidos).all()
        if id_odontologo:
            consulta = consulta.filter(Cita.id_odontologo == id_odontologo)

    if buscar:
        texto = f"%{buscar}%"
        consulta = consulta.filter(or_(Paciente.ci.ilike(texto),
                                       Paciente.nombres.ilike(texto),
                                       Paciente.apellidos.ilike(texto)))
    if fecha:
        consulta = consulta.filter(Cita.fecha == datetime.strptime(fecha, "%Y-%m-%d").date())
    if estado:
        consulta = consulta.filter(Cita.estado == estado)

    pagina = consulta.order_by(Cita.fecha.desc(), Cita.hora.desc()).paginate(
        page=numero, per_page=8, error_out=False)
    return render_template("citas/lista.html", pagina=pagina, odontologos=odontologos,
                           estados=ESTADOS_FILTRO, buscar=buscar, fecha=fecha, estado=estado,
                           id_odontologo=id_odontologo,
                           puede_editar=rol in ROLES, es_admin=rol == "Administrador",
                           es_odontologo=rol == "Odontologo")


@citas.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido(*ROLES)
def nuevo():
    datos = datos_vacios()
    if request.method == "POST":
        datos = datos_del_formulario()
        error = validar(datos)
        if error:
            flash(error, "danger")
        else:
            cita = Cita(id_registrador=current_user.id_usuario)
            guardar(cita, datos)
            db.session.add(cita)
            db.session.commit()
            registrar("Registró una cita", "cita")
            flash("Cita registrada.", "success")
            return redirect(url_for("citas.lista"))
    return mostrar_formulario(datos, editando=False)


@citas.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido(*ROLES)
def editar(id):
    cita = db.get_or_404(Cita, id)
    if cita.estado == "atendida":
        flash("No se puede editar una cita que ya fue atendida.", "warning")
        return redirect(url_for("citas.lista"))

    datos = datos_de_la_cita(cita)
    if request.method == "POST":
        datos = datos_del_formulario()
        error = validar(datos, cita)
        if error:
            flash(error, "danger")
        else:
            guardar(cita, datos)
            db.session.commit()
            registrar("Editó una cita", "cita")
            flash("Cita actualizada.", "success")
            return redirect(url_for("citas.lista"))
    return mostrar_formulario(datos, editando=True)


@citas.route("/<int:id>/cancelar", methods=["POST"])
@login_required
@rol_requerido(*ROLES)
def cancelar(id):
    cita = db.get_or_404(Cita, id)
    if cita.estado == "pendiente":
        cita.estado = "cancelada"
        db.session.commit()
        registrar("Canceló una cita", "cita")
        flash("Cita cancelada.", "success")
    else:
        flash("Solo se pueden cancelar citas pendientes.", "warning")
    return redirect(url_for("citas.lista"))



@citas.route("/<int:id>/eliminar", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def eliminar(id):
    cita = db.get_or_404(Cita, id)
    if cita.pagos or cita.historial:
        flash("No se puede eliminar: la cita tiene pagos o historial. Mejor cancélala.", "warning")
    else:
        db.session.delete(cita)
        db.session.commit()
        registrar("Eliminó una cita", "cita")
        flash("Cita eliminada.", "success")
    return redirect(url_for("citas.lista"))