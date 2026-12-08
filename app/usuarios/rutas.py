from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy import or_
from app.extensiones import db
from app.modelos import Usuario, Rol
from app.decoradores import rol_requerido
from app.utilidades import registrar

usuarios = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@usuarios.route("/")
@login_required
@rol_requerido("Administrador")
def lista():
    buscar = request.args.get("q", "").strip()
    id_rol = request.args.get("rol", type=int)
    estado = request.args.get("estado", "")
    numero = request.args.get("pagina", 1, type=int)

    consulta = Usuario.query
    if buscar:
        texto = f"%{buscar}%"
        consulta = consulta.filter(or_(Usuario.nombre.ilike(texto),
                                       Usuario.correo.ilike(texto)))
    if id_rol:
        consulta = consulta.filter(Usuario.id_rol == id_rol)
    if estado == "activo":
        consulta = consulta.filter(Usuario.estado.is_(True))
    elif estado == "inactivo":
        consulta = consulta.filter(Usuario.estado.is_(False))

    pagina = consulta.order_by(Usuario.nombre).paginate(page=numero, per_page=8, error_out=False)
    return render_template("usuarios/lista.html", pagina=pagina, roles=Rol.query.all(),
                           buscar=buscar, id_rol=id_rol, estado=estado)


@usuarios.route("/nuevo", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def nuevo():
    usuario = Usuario(estado=True)
    if request.method == "POST":
        correo = request.form["correo"].strip().lower()
        contrasena = request.form["contrasena"]
        usuario.nombre = request.form["nombre"].strip()
        usuario.correo = correo
        usuario.id_rol = int(request.form["id_rol"])

        if Usuario.query.filter_by(correo=correo).first():
            flash("Ya existe un usuario con ese correo.", "danger")
        elif len(contrasena) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.", "warning")
        else:
            usuario.guardar_contrasena(contrasena)
            db.session.add(usuario)
            db.session.commit()
            registrar("Creó un usuario", "usuario")
            flash("Usuario creado.", "success")
            return redirect(url_for("usuarios.lista"))
    return render_template("usuarios/formulario.html", usuario=usuario,
                           roles=Rol.query.all(), editando=False)


@usuarios.route("/<int:id>/editar", methods=["GET", "POST"])
@login_required
@rol_requerido("Administrador")
def editar(id):
    usuario = db.get_or_404(Usuario, id)
    es_el_mismo = usuario.id_usuario == current_user.id_usuario

    if request.method == "POST":
        correo = request.form["correo"].strip().lower()
        contrasena = request.form.get("contrasena", "")
        repetido = Usuario.query.filter(Usuario.correo == correo,
                                        Usuario.id_usuario != id).first()
        if repetido:
            flash("Ya existe otro usuario con ese correo.", "danger")
        elif contrasena and len(contrasena) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.", "warning")
        else:
            usuario.nombre = request.form["nombre"].strip()
            usuario.correo = correo
            # el administrador no puede quitarse su propio rol ni desactivarse
            if not es_el_mismo:
                usuario.id_rol = int(request.form["id_rol"])
                usuario.estado = "estado" in request.form
            if contrasena:
                usuario.guardar_contrasena(contrasena)
            db.session.commit()
            registrar("Editó un usuario", "usuario")
            flash("Usuario actualizado.", "success")
            return redirect(url_for("usuarios.lista"))
    return render_template("usuarios/formulario.html", usuario=usuario,
                           roles=Rol.query.all(), editando=True)


@usuarios.route("/<int:id>/estado", methods=["POST"])
@login_required
@rol_requerido("Administrador")
def cambiar_estado(id):
    usuario = db.get_or_404(Usuario, id)
    if usuario.id_usuario == current_user.id_usuario:
        flash("No puedes desactivar tu propia cuenta.", "warning")
    else:
        usuario.estado = not usuario.estado
        db.session.commit()
        accion = "Activó un usuario" if usuario.estado else "Desactivó un usuario"
        registrar(accion, "usuario")
        flash("Estado actualizado.", "success")
    return redirect(url_for("usuarios.lista"))