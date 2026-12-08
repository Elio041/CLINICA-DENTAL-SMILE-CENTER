from functools import wraps
from flask import abort
from flask_login import current_user


def rol_requerido(*roles):
    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            if current_user.rol.nombre_rol not in roles:
                abort(403)
            return funcion(*args, **kwargs)
        return envoltura
    return decorador