from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.extensiones import db
from app.modelos import Paciente
from app.decoradores import rol_requerido
from app.utilidades import registrar

pacientes = Blueprint("pacientes", __name__, url_prefix="/pacientes")
ROLES = ("Administrador", "Recepcionista")


def leer_fecha(texto):
    return datetime.strptime(texto, "%Y-%m-%d").date() if texto else None


def llenar(paciente):
    """Pasa los datos del formulario al paciente."""
    paciente.ci = request.form["ci"].strip()
    paciente.nombres = request.form["nombres"].strip()
    paciente.apellidos = request.form["apellidos"].strip()
    paciente.fecha_nacimiento = leer_fecha(request.form.get("fecha_nacimiento"))
    paciente.sexo = request.form.get("sexo")
    paciente.telefono = request.form.get("telefono", "").strip()
    paciente.correo = request.form.get("correo", "").strip()
    paciente.direccion = request.form.get("direccion", "").strip()


@pacientes.route("/")
@login_required
@rol_requerido(*ROLES, "Odontologo")  # el odontólogo solo puede ver
def lista():
    buscar = request.args.get("q", "").strip()
    numero = request.args.get("pagina", 1, type=int)

    consulta = Paciente.query
    if buscar:
        texto = f"%{buscar}%"
        consulta = consulta.filter(or_(Paciente.ci.ilike(texto),
                                       Paciente.nombres.ilike(texto),
                                       Paciente.apellidos.ilike(texto)))
    pagina = consulta.order_by(Paciente.apellidos).paginate(page=numero, per_page=8, error_out=False)
    return render_template("pacientes/lista.html", pagina=pagina, buscar=buscar,
                           puede_editar=current_user.rol.nombre_rol != "Odontologo")


@pacientes.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido(*ROLES)
def nuevo():
    paciente = Paciente()
    if request.method == "POST":
        llenar(paciente)
        if Paciente.query.filter_by(ci=paciente.ci).first():
            flash("Ya existe un paciente con ese CI.", "danger")
        else:
            db.session.add(paciente)
            db.session.commit()
            registrar("Registró un paciente", "paciente")
            flash("Paciente registrado.", "success")
            return redirect(url_for("pacientes.lista"))
    return render_template("pacientes/formulario.html", paciente=paciente, editando=False)


@pacientes.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido(*ROLES)
def editar(id):
    paciente = db.get_or_404(Paciente, id)
    if request.method == "POST":
        ci = request.form["ci"].strip()
        repetido = Paciente.query.filter(Paciente.ci == ci, Paciente.id_paciente != id).first()
        if repetido:
            flash("Ya existe otro paciente con ese CI.", "danger")
        else:
            llenar(paciente)
            db.session.commit()
            registrar("Editó un paciente", "paciente")
            flash("Datos actualizados.", "success")
            return redirect(url_for("pacientes.lista"))
    return render_template("pacientes/formulario.html", paciente=paciente, editando=True)


@pacientes.route("/<int:id>/eliminar", methods=["POST"])
@login_required
@rol_requerido(*ROLES)
def eliminar(id):
    paciente = db.get_or_404(Paciente, id)
    if paciente.citas:
        flash("No se puede eliminar: el paciente tiene citas registradas.", "warning")
    else:
        for antecedente in paciente.antecedentes:
            db.session.delete(antecedente)
        db.session.delete(paciente)
        db.session.commit()
        registrar("Eliminó un paciente", "paciente")
        flash("Paciente eliminado.", "success")
    return redirect(url_for("pacientes.lista"))