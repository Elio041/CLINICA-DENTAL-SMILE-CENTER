from flask_login import current_user
from app.extensiones import db
from app.modelos import Bitacora


def registrar(accion, tabla):
    """Guarda en la bitácora quién hizo qué."""
    db.session.add(Bitacora(id_usuario=current_user.id_usuario,
                            accion=accion, tabla_afectada=tabla))
    db.session.commit()