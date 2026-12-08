#tablas

from datetime import datetime, date
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensiones import db, login_manager


class Rol(db.Model):
    __tablename__ = "rol"
    id_rol = db.Column(db.Integer, primary_key=True)
    nombre_rol = db.Column(db.String(30), unique=True, nullable=False)


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuario"
    id_usuario = db.Column(db.Integer, primary_key=True)
    id_rol = db.Column(db.Integer, db.ForeignKey("rol.id_rol"), nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    correo = db.Column(db.String(120), unique=True, nullable=False)
    contrasena_hash = db.Column(db.String(255), nullable=False)
    estado = db.Column(db.Boolean, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.now)

    rol = db.relationship("Rol", backref="usuarios")

    def get_id(self):
        return str(self.id_usuario)

    def guardar_contrasena(self, contrasena):
        self.contrasena_hash = generate_password_hash(contrasena)

    def revisar_contrasena(self, contrasena):
        return check_password_hash(self.contrasena_hash, contrasena)


class Especialidad(db.Model):
    __tablename__ = "especialidad"
    id_especialidad = db.Column(db.Integer, primary_key=True)
    nombre_especialidad = db.Column(db.String(80), unique=True, nullable=False)


class Odontologo(db.Model):
    __tablename__ = "odontologo"
    id_odontologo = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"), unique=True)
    id_especialidad = db.Column(db.Integer, db.ForeignKey("especialidad.id_especialidad"))
    nombres = db.Column(db.String(80), nullable=False)
    apellidos = db.Column(db.String(80), nullable=False)
    telefono = db.Column(db.String(20))

    usuario = db.relationship("Usuario", backref=db.backref("odontologo", uselist=False))
    especialidad = db.relationship("Especialidad", backref="odontologos")

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}"


class Horario(db.Model):
    __tablename__ = "horario"
    id_horario = db.Column(db.Integer, primary_key=True)
    id_odontologo = db.Column(db.Integer, db.ForeignKey("odontologo.id_odontologo"), nullable=False)
    dia_semana = db.Column(db.String(15), nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fin = db.Column(db.Time, nullable=False)

    odontologo = db.relationship("Odontologo", backref="horarios")


class Paciente(db.Model):
    __tablename__ = "paciente"
    id_paciente = db.Column(db.Integer, primary_key=True)
    ci = db.Column(db.String(20), unique=True, nullable=False)
    nombres = db.Column(db.String(80), nullable=False)
    apellidos = db.Column(db.String(80), nullable=False)
    fecha_nacimiento = db.Column(db.Date)
    sexo = db.Column(db.String(10))
    telefono = db.Column(db.String(20))
    correo = db.Column(db.String(120))
    direccion = db.Column(db.String(150))
    fecha_registro = db.Column(db.DateTime, default=datetime.now)

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}"

    @property
    def edad(self):
        if not self.fecha_nacimiento:
            return None
        hoy = date.today()
        cumple_pasado = (hoy.month, hoy.day) >= (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        return hoy.year - self.fecha_nacimiento.year - (0 if cumple_pasado else 1)


class Antecedente(db.Model):
    __tablename__ = "antecedente"
    id_antecedente = db.Column(db.Integer, primary_key=True)
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    descripcion = db.Column(db.String(200))
    fecha_registro = db.Column(db.DateTime, default=datetime.now)

    paciente = db.relationship("Paciente", backref="antecedentes")


class Tratamiento(db.Model):
    __tablename__ = "tratamiento"
    id_tratamiento = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    descripcion = db.Column(db.String(200))
    precio = db.Column(db.Numeric(10, 2), nullable=False)
    duracion_min = db.Column(db.Integer)


class Cita(db.Model):
    __tablename__ = "cita"
    id_cita = db.Column(db.Integer, primary_key=True)
    id_paciente = db.Column(db.Integer, db.ForeignKey("paciente.id_paciente"), nullable=False)
    id_odontologo = db.Column(db.Integer, db.ForeignKey("odontologo.id_odontologo"), nullable=False)
    id_registrador = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"))
    fecha = db.Column(db.Date, nullable=False)
    hora = db.Column(db.Time, nullable=False)
    estado = db.Column(db.String(20), default="pendiente")

    # un odontólogo no puede tener dos citas a la misma hora
    __table_args__ = (
        db.UniqueConstraint("id_odontologo", "fecha", "hora", name="cita_unica"),
    )

    paciente = db.relationship("Paciente", backref="citas")
    odontologo = db.relationship("Odontologo", backref="citas")
    registrador = db.relationship("Usuario")

    @property
    def total(self):
        return sum(d.precio_aplicado for d in self.detalles)


class DetalleCita(db.Model):
    __tablename__ = "detalle_cita"
    id_detalle = db.Column(db.Integer, primary_key=True)
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), nullable=False)
    id_tratamiento = db.Column(db.Integer, db.ForeignKey("tratamiento.id_tratamiento"), nullable=False)
    precio_aplicado = db.Column(db.Numeric(10, 2), nullable=False)

    cita = db.relationship("Cita", backref=db.backref("detalles", cascade="all, delete-orphan"))
    tratamiento = db.relationship("Tratamiento")


class HistorialClinico(db.Model):
    __tablename__ = "historial_clinico"
    id_historial = db.Column(db.Integer, primary_key=True)
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), unique=True, nullable=False)
    diagnostico = db.Column(db.Text, nullable=False)
    observaciones = db.Column(db.Text)
    fecha = db.Column(db.DateTime, default=datetime.now)

    cita = db.relationship("Cita", backref=db.backref("historial", uselist=False))

    # el paciente y el odontólogo se sacan de la cita
    @property
    def paciente(self):
        return self.cita.paciente

    @property
    def odontologo(self):
        return self.cita.odontologo


class Receta(db.Model):
    __tablename__ = "receta"
    id_receta = db.Column(db.Integer, primary_key=True)
    id_historial = db.Column(db.Integer, db.ForeignKey("historial_clinico.id_historial"), nullable=False)
    medicamento = db.Column(db.String(100), nullable=False)
    indicaciones = db.Column(db.String(200))

    historial = db.relationship("HistorialClinico", backref="recetas")


class MetodoPago(db.Model):
    __tablename__ = "metodo_pago"
    id_metodo = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)


class Pago(db.Model):
    __tablename__ = "pago"
    id_pago = db.Column(db.Integer, primary_key=True)
    id_cita = db.Column(db.Integer, db.ForeignKey("cita.id_cita"), nullable=False)
    id_metodo = db.Column(db.Integer, db.ForeignKey("metodo_pago.id_metodo"), nullable=False)
    id_cobrador = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"))
    monto = db.Column(db.Numeric(10, 2), nullable=False)
    fecha_pago = db.Column(db.DateTime, default=datetime.now)
    estado = db.Column(db.String(20), default="pagado")

    cita = db.relationship("Cita", backref="pagos")
    metodo = db.relationship("MetodoPago", backref="pagos")
    cobrador = db.relationship("Usuario")


class Bitacora(db.Model):
    __tablename__ = "bitacora"
    id_bitacora = db.Column(db.Integer, primary_key=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuario.id_usuario"))
    accion = db.Column(db.String(100), nullable=False)
    tabla_afectada = db.Column(db.String(50))
    fecha_hora = db.Column(db.DateTime, default=datetime.now)

    usuario = db.relationship("Usuario", backref="bitacoras")


@login_manager.user_loader
def cargar_usuario(id_usuario):
    return db.session.get(Usuario, int(id_usuario))