import pymysql
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..authz import requiere_rol
from ..db import get_connection

perfil = Blueprint("perfil", __name__)


@perfil.route("/perfil", methods=["GET", "POST"])
@requiere_rol()
def mi_perfil():
    mi_id = session["id_usuario"]
    with get_connection() as con, con.cursor() as cur:
        cur.execute("SELECT * FROM usuarios WHERE id_usuario = %s", (mi_id,))
        u = cur.fetchone()
        if not u:
            abort(404)
        if request.method == "GET":
            return render_template("perfil.html", u=u)

        f = request.form
        if f.get("token") != session.get("token"):
            abort(400)
        nombre = f.get("nombre", "").strip()
        correo = f.get("correo", "").strip()
        actual = f.get("actual", "")
        nueva = f.get("nueva", "")
        repetir = f.get("repetir", "")

        if not (nombre and correo):
            flash("Completa nombre y correo.")
            return redirect(url_for("perfil.mi_perfil"))
        if len(nombre) > 100 or len(correo) > 100:
            flash("Nombre y correo no pueden superar los 100 caracteres.")
            return redirect(url_for("perfil.mi_perfil"))

        if not nueva and (actual or repetir):
            flash("Indica la nueva contraseña para cambiarla.")
            return redirect(url_for("perfil.mi_perfil"))

        if nueva:
            if not check_password_hash(u["contrasena_hash"], actual):
                flash("La contraseña actual no es correcta.")
                return redirect(url_for("perfil.mi_perfil"))
            if len(nueva) < 8 or nueva != repetir:
                flash("La nueva contraseña debe tener 8 caracteres o más y coincidir.")
                return redirect(url_for("perfil.mi_perfil"))
        try:
            cur.execute(
                "UPDATE usuarios SET nombre=%s, correo=%s WHERE id_usuario=%s",
                (nombre, correo, mi_id))
            if nueva:
                cur.execute(
                    "UPDATE usuarios SET contrasena_hash=%s WHERE id_usuario=%s",
                    (generate_password_hash(nueva), mi_id))
            cur.execute(
                "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
                "id_registro_afectado, descripcion) VALUES (%s, 'EDITAR', 'usuarios', %s, %s)",
                (mi_id, mi_id, "Actualiza su perfil"))
            con.commit()
        except pymysql.err.IntegrityError:
            flash("Ese correo ya está registrado.")
            return redirect(url_for("perfil.mi_perfil"))
    session["nombre"] = nombre
    flash("Datos guardados.", "ok")
    return redirect(url_for("perfil.mi_perfil"))