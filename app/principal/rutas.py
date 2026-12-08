from datetime import date
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func, extract
from app.extensiones import db
from app.modelos import Cita, Paciente, Pago

principal = Blueprint("principal", __name__)


@principal.route("/inicio")
@login_required
def inicio():
    rol = current_user.rol.nombre_rol
    hoy = date.today()

    if rol == "Administrador":
        citas_hoy = Cita.query.filter_by(fecha=hoy).count()
        total_pacientes = Paciente.query.count()
        ingresos_mes = db.session.query(func.coalesce(func.sum(Pago.monto), 0)).filter(
            extract("month", Pago.fecha_pago) == hoy.month,
            extract("year", Pago.fecha_pago) == hoy.year,
        ).scalar()
        proximas = Cita.query.filter(Cita.fecha >= hoy).order_by(Cita.fecha, Cita.hora).limit(5).all()
        return render_template("inicio_admin.html", citas_hoy=citas_hoy,
                               total_pacientes=total_pacientes,
                               ingresos_mes=ingresos_mes, proximas=proximas)

    if rol == "Odontologo":
        citas = []
        if current_user.odontologo:
            citas = Cita.query.filter_by(
                id_odontologo=current_user.odontologo.id_odontologo, fecha=hoy
            ).order_by(Cita.hora).all()
        return render_template("inicio_odontologo.html", citas=citas)

    citas = Cita.query.filter_by(fecha=hoy).order_by(Cita.hora).all()
    return render_template("inicio_recepcion.html", citas=citas)