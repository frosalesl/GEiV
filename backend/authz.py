from functools import wraps

from flask import abort, redirect, session, url_for

from .db import get_connection


def requiere_rol(*roles):
    def decorador(vista):
        @wraps(vista)
        def envuelta(*args, **kwargs):
            if "id_usuario" not in session:
                return redirect(url_for("auth.login"))
            with get_connection() as con, con.cursor() as cur:
                cur.execute(
                    "SELECT r.nombre_rol FROM usuarios u "
                    "JOIN roles r ON r.id_rol = u.id_rol "
                    "WHERE u.id_usuario = %s AND u.estado = 'Activo'",
                    (session["id_usuario"],))
                u = cur.fetchone()
            if not u:
                session.clear()
                return redirect(url_for("auth.login"))
            session["rol"] = u["nombre_rol"]
            if roles and u["nombre_rol"] not in roles:
                abort(403)
            return vista(*args, **kwargs)
        return envuelta
    return decorador