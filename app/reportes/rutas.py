from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO
from flask import Blueprint, render_template, request, send_file
from flask_login import login_required
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.extensiones import db
from app.modelos import Paciente, Odontologo, Tratamiento, Cita, Pago
from app.decoradores import rol_requerido
from app.utilidades import registrar

reportes = Blueprint("reportes", __name__, url_prefix="/reportes")

PERIODOS = {"mes": "Este mes", "mes_pasado": "Mes pasado",
            "anio": "Este año", "todo": "Todo"}


def rango(periodo):
    """Devuelve la fecha de inicio y la de fin del periodo."""
    hoy = date.today()
    if periodo == "mes_pasado":
        fin = hoy.replace(day=1) - timedelta(days=1)
        return fin.replace(day=1), fin
    if periodo == "anio":
        return date(hoy.year, 1, 1), date(hoy.year, 12, 31)
    if periodo == "todo":
        return date(2000, 1, 1), date(2100, 12, 31)
    # este mes
    primero_siguiente = (hoy.replace(day=28) + timedelta(days=4)).replace(day=1)
    return hoy.replace(day=1), primero_siguiente - timedelta(days=1)


def dinero(valor):
    return f"Bs. {Decimal(str(valor)):.2f}"


def calcular(periodo):
    inicio, fin = rango(periodo)
    citas = Cita.query.filter(Cita.fecha >= inicio, Cita.fecha <= fin).all()
    atendidas = [c for c in citas if c.estado == "atendida"]

    pagos = Pago.query.filter(Pago.estado == "pagado",
                              db.func.date(Pago.fecha_pago) >= inicio.isoformat(),
                              db.func.date(Pago.fecha_pago) <= fin.isoformat()).all()
    cobrado = sum((Decimal(str(p.monto)) for p in pagos), Decimal("0"))

    facturado = Decimal("0")
    por_cobrar = Decimal("0")
    por_tratamiento = {}
    for cita in atendidas:
        total = Decimal(str(cita.total))
        pagado = sum((Decimal(str(p.monto)) for p in cita.pagos if p.estado == "pagado"),
                     Decimal("0"))
        facturado += total
        por_cobrar += total - pagado
        for detalle in cita.detalles:
            nombre = detalle.tratamiento.nombre
            por_tratamiento[nombre] = por_tratamiento.get(nombre, Decimal("0")) + \
                Decimal(str(detalle.precio_aplicado))

    return {
        "inicio": inicio, "fin": fin,
        "tarjetas": [
            ("Total de pacientes", Paciente.query.count()),
            ("Total de odontólogos", Odontologo.query.count()),
            ("Tratamientos", Tratamiento.query.count()),
            ("Clientes atendidos", len({c.id_paciente for c in atendidas})),
        ],
        "resumen": [
            ("Citas pendientes", sum(1 for c in citas if c.estado == "pendiente")),
            ("Citas atendidas", len(atendidas)),
            ("Citas canceladas", sum(1 for c in citas if c.estado == "cancelada")),
            ("Facturado en citas atendidas", dinero(facturado)),
            ("Total cobrado en el periodo", dinero(cobrado)),
            ("Saldo por cobrar (citas atendidas)", dinero(por_cobrar)),
        ],
        "tratamientos": sorted(((n, dinero(m)) for n, m in por_tratamiento.items()),
                               key=lambda fila: Decimal(fila[1][4:]), reverse=True),
    }


@reportes.route("/")
@login_required
@rol_requerido("Administrador")
def inicio():
    periodo = request.args.get("periodo", "mes")
    if periodo not in PERIODOS:
        periodo = "mes"
    return render_template("reportes/inicio.html", periodo=periodo,
                           periodos=PERIODOS, datos=calcular(periodo))


def tabla_pdf(encabezado, filas):
    tabla = Table([encabezado] + [list(f) for f in filas], hAlign="LEFT", colWidths=[300, 150])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d9488")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    return tabla


@reportes.route("/pdf")
@login_required
@rol_requerido("Administrador")
def pdf():
    periodo = request.args.get("periodo", "mes")
    if periodo not in PERIODOS:
        periodo = "mes"
    datos = calcular(periodo)
    estilos = getSampleStyleSheet()

    elementos = [
        Paragraph("Clínica Dental Smile Center", estilos["Title"]),
        Paragraph(f"Reporte: {PERIODOS[periodo]} "
                  f"({datos['inicio'].strftime('%d/%m/%Y')} al {datos['fin'].strftime('%d/%m/%Y')})",
                  estilos["Normal"]),
        Spacer(1, 14),
        Paragraph("Datos generales", estilos["Heading3"]),
        tabla_pdf(["Concepto", "Cantidad"], datos["tarjetas"]),
        Spacer(1, 14),
        Paragraph("Resumen del periodo", estilos["Heading3"]),
        tabla_pdf(["Concepto", "Valor"], datos["resumen"]),
        Spacer(1, 14),
        Paragraph("Ingreso por tratamiento", estilos["Heading3"]),
    ]
    if datos["tratamientos"]:
        elementos.append(tabla_pdf(["Tratamiento", "Monto"], datos["tratamientos"]))
    else:
        elementos.append(Paragraph("Sin citas atendidas en este periodo.", estilos["Normal"]))

    archivo = BytesIO()
    SimpleDocTemplate(archivo, pagesize=A4, title="Reporte").build(elementos)
    archivo.seek(0)
    registrar("Exportó un reporte en PDF", "reporte")
    return send_file(archivo, mimetype="application/pdf", as_attachment=True,
                     download_name=f"reporte_{periodo}.pdf")