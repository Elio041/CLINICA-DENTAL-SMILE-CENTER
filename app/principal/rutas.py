from datetime import date
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func, extract
from app.extensiones import db
from app.modelos import Cita, Paciente, Pago, Tratamiento, DetalleCita

principal = Blueprint("principal", __name__)

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def citas_por_mes(hoy):
    """Cantidad de citas (sin contar canceladas) de los últimos 6 meses."""
    claves = []
    anio, mes = hoy.year, hoy.month
    for _ in range(6):
        claves.append((anio, mes))
        mes -= 1
        if mes == 0:
            anio, mes = anio - 1, 12
    claves.reverse()

    primero = date(claves[0][0], claves[0][1], 1)
    cuenta = {clave: 0 for clave in claves}
    for cita in Cita.query.filter(Cita.fecha >= primero, Cita.estado != "cancelada").all():
        clave = (cita.fecha.year, cita.fecha.month)
        if clave in cuenta:
            cuenta[clave] += 1

    etiquetas = [f"{MESES[m - 1]} {a}" for a, m in claves]
    return etiquetas, [cuenta[c] for c in claves]


def ingreso_por_tratamiento(anio):
    """Suma de precio_aplicado por tratamiento en las citas atendidas del año."""
    filas = (db.session.query(Tratamiento.nombre, func.sum(DetalleCita.precio_aplicado))
             .join(DetalleCita, DetalleCita.id_tratamiento == Tratamiento.id_tratamiento)
             .join(Cita, Cita.id_cita == DetalleCita.id_cita)
             .filter(Cita.estado == "atendida", extract("year", Cita.fecha) == anio)
             .group_by(Tratamiento.nombre).all())
    return [f[0] for f in filas], [float(f[1]) for f in filas]


@principal.route("/inicio")
@login_required
def inicio():
    rol = current_user.rol.nombre_rol
    hoy = date.today()

    if rol == "Administrador":
        citas_hoy = Cita.query.filter(Cita.fecha == hoy, Cita.estado != "cancelada").count()
        total_pacientes = Paciente.query.count()
        ingresos_mes = db.session.query(func.coalesce(func.sum(Pago.monto), 0)).filter(
            Pago.estado == "pagado",
            extract("month", Pago.fecha_pago) == hoy.month,
            extract("year", Pago.fecha_pago) == hoy.year,
        ).scalar()
        proximas = (Cita.query.filter(Cita.fecha >= hoy, Cita.estado == "pendiente")
                    .order_by(Cita.fecha, Cita.hora).limit(5).all())
        meses, por_mes = citas_por_mes(hoy)
        etiquetas, valores = ingreso_por_tratamiento(hoy.year)
        return render_template("inicio_admin.html", citas_hoy=citas_hoy,
                               total_pacientes=total_pacientes, ingresos_mes=ingresos_mes,
                               proximas=proximas, meses=meses, citas_por_mes=por_mes,
                               ingreso_etiquetas=etiquetas, ingreso_valores=valores,
                               anio=hoy.year)

    if rol == "Odontologo":
        citas = []
        if current_user.odontologo:
            citas = Cita.query.filter(
                Cita.id_odontologo == current_user.odontologo.id_odontologo,
                Cita.fecha == hoy, Cita.estado != "cancelada").order_by(Cita.hora).all()
        return render_template("inicio_odontologo.html", citas=citas,
                               pendientes=sum(1 for c in citas if c.estado == "pendiente"),
                               atendidas=sum(1 for c in citas if c.estado == "atendida"))

    citas = Cita.query.filter(Cita.fecha == hoy).order_by(Cita.hora).all()
    cobrado_hoy = db.session.query(func.coalesce(func.sum(Pago.monto), 0)).filter(
        Pago.estado == "pagado", func.date(Pago.fecha_pago) == hoy.isoformat()).scalar()
    return render_template("inicio_recepcion.html", citas=citas,
                           pendientes=sum(1 for c in citas if c.estado == "pendiente"),
                           cobrado_hoy=cobrado_hoy)
