from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.extensiones import db
from app.modelos import Especialidad
from app.decoradores import rol_requerido
from app.utilidades import registrar

especialidades = Blueprint("especialidades", __name__, url_prefix="/especialidades")


@especialidades.route("/", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def lista():
    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        if not nombre:
            flash("Escribe el nombre de la especialidad.", "warning")
        elif Especialidad.query.filter_by(nombre_especialidad=nombre).first():
            flash("Esa especialidad ya existe.", "danger")
        else:
            db.session.add(Especialidad(nombre_especialidad=nombre))
            db.session.commit()
            registrar("Creó una especialidad", "especialidad")
            flash("Especialidad guardada.", "success")
        return redirect(url_for("especialidades.lista"))

    todas = Especialidad.query.order_by(Especialidad.nombre_especialidad).all()
    return render_template("especialidades/lista.html", especialidades=todas)


@especialidades.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def editar(id):
    especialidad = db.get_or_404(Especialidad, id)
    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        repetida = Especialidad.query.filter(Especialidad.nombre_especialidad == nombre,
                                             Especialidad.id_especialidad != id).first()
        if not nombre:
            flash("Escribe el nombre de la especialidad.", "warning")
        elif repetida:
            flash("Ya existe otra especialidad con ese nombre.", "danger")
        else:
            especialidad.nombre_especialidad = nombre
            db.session.commit()
            registrar("Editó una especialidad", "especialidad")
            flash("Especialidad actualizada.", "success")
            return redirect(url_for("especialidades.lista"))
    return render_template("especialidades/editar.html", especialidad=especialidad)


@especialidades.route("/<int:id>/eliminar", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def eliminar(id):
    especialidad = db.get_or_404(Especialidad, id)
    if especialidad.odontologos:
        flash("No se puede eliminar: hay odontólogos con esta especialidad.", "warning")
    else:
        db.session.delete(especialidad)
        db.session.commit()
        registrar("Eliminó una especialidad", "especialidad")
        flash("Especialidad eliminada.", "success")
    return redirect(url_for("especialidades.lista"))