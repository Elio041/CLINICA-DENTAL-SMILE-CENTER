from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from sqlalchemy import or_
from app.extensiones import db
from app.modelos import Odontologo, Especialidad, Usuario, Rol, Horario
from app.decoradores import rol_requerido
from app.utilidades import registrar

odontologos = Blueprint("odontologos", __name__, url_prefix="/odontologos")
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]


def usuarios_disponibles():
    """Usuarios con rol Odontologo que todavía no tienen su ficha."""
    rol = Rol.query.filter_by(nombre_rol="Odontologo").first()
    usuarios = Usuario.query.filter_by(id_rol=rol.id_rol, estado=True).order_by(Usuario.nombre).all()
    return [u for u in usuarios if u.odontologo is None]


def llenar(odontologo):
    """Pasa los datos del formulario al odontólogo."""
    odontologo.nombres = request.form["nombres"].strip()
    odontologo.apellidos = request.form["apellidos"].strip()
    odontologo.telefono = request.form.get("telefono", "").strip()
    odontologo.id_especialidad = int(request.form["id_especialidad"])


@odontologos.route("/")
@login_required
@rol_requerido("Administrador")
def lista():
    buscar = request.args.get("q", "").strip()
    numero = request.args.get("pagina", 1, type=int)

    consulta = Odontologo.query.outerjoin(Especialidad)
    if buscar:
        texto = f"%{buscar}%"
        consulta = consulta.filter(or_(Odontologo.nombres.ilike(texto),
                                       Odontologo.apellidos.ilike(texto),
                                       Especialidad.nombre_especialidad.ilike(texto)))
    pagina = consulta.order_by(Odontologo.apellidos).paginate(page=numero, per_page=8, error_out=False)
    return render_template("odontologos/lista.html", pagina=pagina, buscar=buscar)


@odontologos.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def nuevo():
    disponibles = usuarios_disponibles()
    especialidades = Especialidad.query.order_by(Especialidad.nombre_especialidad).all()

    if not disponibles:
        flash("Primero crea un usuario con rol Odontologo en el módulo Usuarios.", "warning")
        return redirect(url_for("odontologos.lista"))
    if not especialidades:
        flash("Primero crea al menos una especialidad.", "warning")
        return redirect(url_for("odontologos.lista"))

    odontologo = Odontologo()
    if request.method == "POST":
        llenar(odontologo)
        odontologo.id_usuario = int(request.form["id_usuario"])
        db.session.add(odontologo)
        db.session.commit()
        registrar("Registró un odontólogo", "odontologo")
        flash("Odontólogo registrado. Ahora puedes agregar sus horarios.", "success")
        return redirect(url_for("odontologos.editar", id=odontologo.id_odontologo))
    return render_template("odontologos/formulario.html", odontologo=odontologo, editando=False,
                           usuarios=disponibles, especialidades=especialidades, dias=DIAS)


@odontologos.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def editar(id):
    odontologo = db.get_or_404(Odontologo, id)
    if request.method == "POST":
        llenar(odontologo)
        db.session.commit()
        registrar("Editó un odontólogo", "odontologo")
        flash("Datos actualizados.", "success")
        return redirect(url_for("odontologos.lista"))
    especialidades = Especialidad.query.order_by(Especialidad.nombre_especialidad).all()
    return render_template("odontologos/formulario.html", odontologo=odontologo, editando=True,
                           usuarios=[], especialidades=especialidades, dias=DIAS)


@odontologos.route("/<int:id>/eliminar", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def eliminar(id):
    odontologo = db.get_or_404(Odontologo, id)
    if odontologo.citas:
        flash("No se puede eliminar: el odontólogo tiene citas registradas.", "warning")
    else:
        for horario in odontologo.horarios:
            db.session.delete(horario)
        db.session.delete(odontologo)
        db.session.commit()
        registrar("Eliminó un odontólogo", "odontologo")
        flash("Odontólogo eliminado.", "success")
    return redirect(url_for("odontologos.lista"))


@odontologos.route("/<int:id>/horarios", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def agregar_horario(id):
    odontologo = db.get_or_404(Odontologo, id)
    inicio = datetime.strptime(request.form["hora_inicio"], "%H:%M").time()
    fin = datetime.strptime(request.form["hora_fin"], "%H:%M").time()

    if fin <= inicio:
        flash("La hora de fin debe ser mayor que la hora de inicio.", "danger")
    else:
        db.session.add(Horario(id_odontologo=id, dia_semana=request.form["dia_semana"],
                               hora_inicio=inicio, hora_fin=fin))
        db.session.commit()
        registrar("Agregó un horario", "horario")
        flash("Horario agregado.", "success")
    return redirect(url_for("odontologos.editar", id=odontologo.id_odontologo))


@odontologos.route("/horarios/<int:id>/eliminar", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def eliminar_horario(id):
    horario = db.get_or_404(Horario, id)
    id_odontologo = horario.id_odontologo
    db.session.delete(horario)
    db.session.commit()
    registrar("Eliminó un horario", "horario")
    flash("Horario eliminado.", "success")
    return redirect(url_for("odontologos.editar", id=id_odontologo))