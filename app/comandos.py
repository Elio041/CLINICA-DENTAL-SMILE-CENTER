from app.extensiones import db
from app.modelos import Rol, Usuario, Especialidad, Odontologo


def registrar_comandos(app):
    @app.cli.command("crear-usuarios")
    def crear_usuarios():
        """Crea los 3 roles y un usuario de cada uno."""
        for nombre in ["Administrador", "Odontologo", "Recepcionista"]:
            if not Rol.query.filter_by(nombre_rol=nombre).first():
                db.session.add(Rol(nombre_rol=nombre))
        db.session.commit()

        datos = [
            ("Admin Smile", "admin@smile.com", "Administrador"),
            ("Dr. Carlos Rojas", "odontologo@smile.com", "Odontologo"),
            ("Ana Quispe", "recepcion@smile.com", "Recepcionista"),
        ]
        for nombre, correo, nombre_rol in datos:
            if Usuario.query.filter_by(correo=correo).first():
                continue
            usuario = Usuario(nombre=nombre, correo=correo,
                              rol=Rol.query.filter_by(nombre_rol=nombre_rol).first())
            usuario.guardar_contrasena("123456")
            db.session.add(usuario)
        db.session.commit()

        # el odontólogo necesita también su ficha de odontólogo
        especialidad = Especialidad.query.filter_by(nombre_especialidad="Odontología general").first()
        if not especialidad:
            especialidad = Especialidad(nombre_especialidad="Odontología general")
            db.session.add(especialidad)
            db.session.commit()

        usuario_odontologo = Usuario.query.filter_by(correo="odontologo@smile.com").first()
        if not usuario_odontologo.odontologo:
            db.session.add(Odontologo(usuario=usuario_odontologo, especialidad=especialidad,
                                      nombres="Carlos", apellidos="Rojas", telefono="70000000"))
            db.session.commit()

        print("Listo. Contraseña de los tres usuarios de prueba: 123456")