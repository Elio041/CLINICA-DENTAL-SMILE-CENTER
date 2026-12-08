from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensiones import db
from app.modelos import Cita, Paciente, HistorialClinico, Receta, Antecedente
from app.decoradores import rol_requerido
from app.utilidades import registrar

historial = Blueprint("historial", __name__, url_prefix="/historial")
ROLES = ("Administrador", "Odontologo")


def calcular_edad(paciente):
    nacimiento = paciente.fecha_nacimiento
    if not nacimiento:
        return None
    hoy = date.today()
    return hoy.year - nacimiento.year - ((hoy.month, hoy.day) < (nacimiento.month, nacimiento.day))


@historial.route("/")
@login_required
@rol_requerido(*ROLES)
def inicio():
    ci = request.args.get("ci", "").strip()
    paciente = None
    notas = []
    if ci:
        paciente = Paciente.query.filter_by(ci=ci).first()
        if paciente:
            notas = (HistorialClinico.query
                     .join(Cita, HistorialClinico.id_cita == Cita.id_cita)
                     .filter(Cita.id_paciente == paciente.id_paciente)
                     .order_by(HistorialClinico.fecha.desc(),
                               HistorialClinico.id_historial.desc()).all())
        else:
            flash("No hay ningún paciente con ese CI.", "warning")
    return render_template("historial/inicio.html", ci=ci, paciente=paciente, notas=notas,
                           edad=calcular_edad(paciente) if paciente else None)


@historial.route("/atender/<int:id>", methods=["GET", "POST"])
@login_required
@rol_requerido("Odontologo")
def atender(id):
    cita = db.get_or_404(Cita, id)
    propio = current_user.odontologo
    if not propio or cita.id_odontologo != propio.id_odontologo:
        flash("Esa cita no es tuya.", "danger")
        return redirect(url_for("citas.lista"))
    if cita.estado != "pendiente":
        flash("Solo se pueden atender citas pendientes.", "warning")
        return redirect(url_for("citas.lista"))

    if request.method == "POST":
        diagnostico = request.form.get("diagnostico", "").strip()
        if not diagnostico:
            flash("Escribe el diagnóstico.", "danger")
        else:
            nota = HistorialClinico(id_cita=cita.id_cita,
                                    diagnostico=diagnostico,
                                    observaciones=request.form.get("observaciones", "").strip(),
                                    fecha=datetime.now()
)
            medicamentos = request.form.getlist("medicamento")
            indicaciones = request.form.getlist("indicaciones")
            for medicamento, indicacion in zip(medicamentos, indicaciones):
                if medicamento.strip():
                    nota.recetas.append(Receta(medicamento=medicamento.strip(),
                                               indicaciones=indicacion.strip()))
            cita.estado = "atendida"
            db.session.add(nota)
            db.session.commit()
            registrar("Atendió una cita y guardó el historial", "historial_clinico")
            flash("Atención guardada. La cita quedó como atendida.", "success")
            return redirect(url_for("historial.inicio", ci=cita.paciente.ci))
    return render_template("historial/atender.html", cita=cita)


@historial.route("/antecedente/<int:id_paciente>", methods=["POST"])
@login_required
@rol_requerido(*ROLES)
def agregar_antecedente(id_paciente):
    paciente = db.get_or_404(Paciente, id_paciente)
    tipo = request.form.get("tipo", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    if not tipo or not descripcion:
        flash("Completa el tipo y la descripción del antecedente.", "danger")
    else:
        db.session.add(Antecedente(id_paciente=paciente.id_paciente,
                                   tipo=tipo, descripcion=descripcion))
        db.session.commit()
        registrar("Agregó un antecedente", "antecedente")
        flash("Antecedente agregado.", "success")
    return redirect(url_for("historial.inicio", ci=paciente.ci))