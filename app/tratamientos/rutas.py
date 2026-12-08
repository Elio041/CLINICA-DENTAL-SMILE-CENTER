from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app.extensiones import db
from app.modelos import Tratamiento, DetalleCita
from app.decoradores import rol_requerido
from app.utilidades import registrar

tratamientos = Blueprint("tratamientos", __name__, url_prefix="/tratamientos")


def llenar(tratamiento):
    """Pasa los datos del formulario al tratamiento."""
    tratamiento.nombre = request.form["nombre"].strip()
    tratamiento.descripcion = request.form.get("descripcion", "").strip()
    tratamiento.precio = Decimal(request.form["precio"])
    duracion = request.form.get("duracion_min")
    tratamiento.duracion_min = int(duracion) if duracion else None


@tratamientos.route("/")
@login_required
@rol_requerido("Administrador")
def lista():
    buscar = request.args.get("q", "").strip()
    consulta = Tratamiento.query
    if buscar:
        consulta = consulta.filter(Tratamiento.nombre.ilike(f"%{buscar}%"))
    return render_template("tratamientos/lista.html",
                           tratamientos=consulta.order_by(Tratamiento.nombre).all(),
                           buscar=buscar)


@tratamientos.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def nuevo():
    tratamiento = Tratamiento()
    if request.method == "POST":
        llenar(tratamiento)
        db.session.add(tratamiento)
        db.session.commit()
        registrar("Creó un tratamiento", "tratamiento")
        flash("Tratamiento guardado.", "success")
        return redirect(url_for("tratamientos.lista"))
    return render_template("tratamientos/formulario.html", tratamiento=tratamiento, editando=False)


@tratamientos.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def editar(id):
    tratamiento = db.get_or_404(Tratamiento, id)
    if request.method == "POST":
        llenar(tratamiento)
        db.session.commit()
        registrar("Editó un tratamiento", "tratamiento")
        flash("Tratamiento actualizado.", "success")
        return redirect(url_for("tratamientos.lista"))
    return render_template("tratamientos/formulario.html", tratamiento=tratamiento, editando=True)


@tratamientos.route("/<int:id>/eliminar", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def eliminar(id):
    tratamiento = db.get_or_404(Tratamiento, id)
    if DetalleCita.query.filter_by(id_tratamiento=id).first():
        flash("No se puede eliminar: el tratamiento ya se usó en citas.", "warning")
    else:
        db.session.delete(tratamiento)
        db.session.commit()
        registrar("Eliminó un tratamiento", "tratamiento")
        flash("Tratamiento eliminado.", "success")
    return redirect(url_for("tratamientos.lista"))