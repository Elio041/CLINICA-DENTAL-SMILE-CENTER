from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.extensiones import db
from app.modelos import Pago, MetodoPago, Cita, Paciente
from app.decoradores import rol_requerido
from app.utilidades import registrar

pagos = Blueprint("pagos", __name__, url_prefix="/pagos")
ROLES = ("Administrador", "Recepcionista")


def pagado(cita):
    """Suma de los pagos vigentes de la cita."""
    return sum((Decimal(str(p.monto)) for p in cita.pagos if p.estado == "pagado"),
               Decimal("0"))


def saldo(cita):
    return Decimal(str(cita.total)) - pagado(cita)


def citas_con_saldo():
    """Citas no canceladas que todavía tienen algo por cobrar."""
    citas = Cita.query.filter(Cita.estado != "cancelada").order_by(Cita.fecha.desc()).all()
    return [(c, saldo(c)) for c in citas if saldo(c) > 0]


def mostrar_formulario(datos):
    return render_template("pagos/formulario.html", datos=datos,
                           citas=citas_con_saldo(),
                           metodos=MetodoPago.query.order_by(MetodoPago.nombre).all())


@pagos.route("/")
@login_required
@rol_requerido(*ROLES)
def lista():
    buscar = request.args.get("q", "").strip()
    fecha = request.args.get("fecha", "")
    numero = request.args.get("pagina", 1, type=int)

    consulta = Pago.query.join(Cita).join(Paciente)
    if buscar:
        texto = f"%{buscar}%"
        consulta = consulta.filter(or_(Paciente.ci.ilike(texto),
                                       Paciente.nombres.ilike(texto),
                                       Paciente.apellidos.ilike(texto)))
    if fecha:
        consulta = consulta.filter(Pago.fecha_pago == datetime.strptime(fecha, "%Y-%m-%d").date())

    pagina = consulta.order_by(Pago.fecha_pago.desc(), Pago.id_pago.desc()).paginate(
        page=numero, per_page=8, error_out=False)
    return render_template("pagos/lista.html", pagina=pagina, buscar=buscar, fecha=fecha,
                           es_admin=current_user.rol.nombre_rol == "Administrador")


@pagos.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido(*ROLES)
def nuevo():
    datos = {"id_cita": request.args.get("cita", type=int), "id_metodo": None, "monto": ""}
    if request.method == "POST":
        datos = {"id_cita": request.form.get("id_cita", type=int),
                 "id_metodo": request.form.get("id_metodo", type=int),
                 "monto": request.form.get("monto", "").strip()}
        cita = db.session.get(Cita, datos["id_cita"]) if datos["id_cita"] else None
        metodo = db.session.get(MetodoPago, datos["id_metodo"]) if datos["id_metodo"] else None
        try:
            monto = Decimal(datos["monto"])
        except InvalidOperation:
            monto = Decimal("0")

        if not cita or not metodo:
            flash("Elige la cita y el método de pago.", "danger")
        elif cita.estado == "cancelada":
            flash("No se puede cobrar una cita cancelada.", "danger")
        elif monto <= 0:
            flash("El monto debe ser mayor a cero.", "danger")
        elif monto > saldo(cita):
            flash(f"El monto supera el saldo pendiente (Bs. {saldo(cita)}).", "danger")
        else:
            pago = Pago(id_cita=cita.id_cita, id_metodo=metodo.id_metodo,
                        id_cobrador=current_user.id_usuario, monto=monto,
                        fecha_pago=date.today(), estado="pagado")
            db.session.add(pago)
            db.session.commit()
            registrar("Registró un pago", "pago")
            flash("Pago registrado.", "success")
            return redirect(url_for("pagos.comprobante", id=pago.id_pago))
    return mostrar_formulario(datos)


@pagos.route("/<int:id>/comprobante")
@login_required
@rol_requerido(*ROLES)
def comprobante(id):
    pago = db.get_or_404(Pago, id)
    return render_template("pagos/comprobante.html", pago=pago, saldo=saldo(pago.cita))


@pagos.route("/<int:id>/anular", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def anular(id):
    pago = db.get_or_404(Pago, id)
    if pago.estado == "pagado":
        pago.estado = "anulado"
        db.session.commit()
        registrar("Anuló un pago", "pago")
        flash("Pago anulado.", "success")
    return redirect(url_for("pagos.lista"))


@pagos.route("/metodo", methods=["GET", "POST"])
@login_required
@rol_requerido(*ROLES)
def metodo():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        if not nombre:
            flash("Escribe el nombre del método.", "danger")
        elif MetodoPago.query.filter(db.func.lower(MetodoPago.nombre) == nombre.lower()).first():
            flash("Ese método ya existe.", "warning")
        else:
            db.session.add(MetodoPago(nombre=nombre))
            db.session.commit()
            registrar("Creó un método de pago", "metodo_pago")
            flash("Método de pago creado.", "success")
            return redirect(url_for("pagos.metodo"))
    return render_template("pagos/metodo.html",
                           metodos=MetodoPago.query.order_by(MetodoPago.nombre).all())