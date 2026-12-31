import pymysql
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

from ..authz import requiere_rol
from ..db import get_connection

admin = Blueprint("admin", __name__)


@admin.get("/usuarios")
@requiere_rol("Administrador")
def usuarios():
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT u.id_usuario, u.id_rol, u.nombre, u.correo, u.nombre_usuario, "
            "u.estado, r.nombre_rol FROM usuarios u "
            "JOIN roles r ON r.id_rol = u.id_rol ORDER BY u.nombre")
        lista = cur.fetchall()
        cur.execute("SELECT id_rol, nombre_rol FROM roles ORDER BY id_rol")
        roles = cur.fetchall()
    editar = request.args.get("editar", type=int)
    actual = next((u for u in lista if u["id_usuario"] == editar), None)
    return render_template("usuarios.html", usuarios=lista, roles=roles, actual=actual)


@admin.post("/usuarios")
@requiere_rol("Administrador")
def guardar():
    f = request.form
    if f.get("token") != session.get("token"):
        abort(400)
    id_usuario = f.get("id_usuario", type=int)
    nombre = f.get("nombre", "").strip()
    correo = f.get("correo", "").strip()
    usuario = f.get("usuario", "").strip()
    id_rol = f.get("id_rol", type=int)
    estado = f.get("estado")
    clave = f.get("clave", "")
    volver = redirect(url_for("admin.usuarios", editar=id_usuario))

    if not (nombre and correo and usuario and id_rol) or estado not in ("Activo", "Inactivo"):
        flash("Completa todos los campos.")
        return volver
    if (not id_usuario or clave) and len(clave) < 8:
        flash("La contraseña debe tener al menos 8 caracteres.")
        return volver

    try:
        with get_connection() as con, con.cursor() as cur:
            if id_usuario == session["id_usuario"]:
                cur.execute("SELECT id_rol FROM usuarios WHERE id_usuario = %s", (id_usuario,))
                if estado == "Inactivo" or cur.fetchone()["id_rol"] != id_rol:
                    flash("No puedes desactivar tu cuenta ni cambiar tu perfil.")
                    return volver
            datos = (id_rol, nombre, correo, usuario, estado)
            if id_usuario:
                cur.execute(
                    "UPDATE usuarios SET id_rol=%s, nombre=%s, correo=%s, "
                    "nombre_usuario=%s, estado=%s WHERE id_usuario=%s",
                    datos + (id_usuario,))
                if clave:
                    cur.execute(
                        "UPDATE usuarios SET contrasena_hash=%s, intentos_fallidos=0, "
                        "bloqueado_hasta=NULL WHERE id_usuario=%s",
                        (generate_password_hash(clave), id_usuario))
                accion, afectado = "EDITAR", id_usuario
            else:
                cur.execute(
                    "INSERT INTO usuarios (id_rol, nombre, correo, nombre_usuario, estado, "
                    "contrasena_hash) VALUES (%s, %s, %s, %s, %s, %s)",
                    datos + (generate_password_hash(clave),))
                accion, afectado = "CREAR", cur.lastrowid
            cur.execute(
                "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
                "id_registro_afectado, descripcion) VALUES (%s, %s, 'usuarios', %s, %s)",
                (session["id_usuario"], accion, afectado, f"Cuenta {usuario} ({estado})"))
            con.commit()
    except pymysql.err.IntegrityError:
        flash("El usuario o el correo ya existen.")
        return volver

    flash("Cuenta guardada.", "ok")
    return redirect(url_for("admin.usuarios"))

@admin.get("/historial")
@requiere_rol("Administrador")
def historial():
    entidades = ["usuarios", "instituciones", "convenios", "actividades"]
    entidad = request.args.get("entidad", "")
    sql = ("SELECT h.fecha_hora, u.nombre_usuario, h.accion, h.entidad_afectada, "
           "h.descripcion FROM historial_cambios h "
           "JOIN usuarios u ON u.id_usuario = h.id_usuario")
    datos = []
    if entidad in entidades:
        sql += " WHERE h.entidad_afectada = %s"
        datos.append(entidad)
    with get_connection() as con, con.cursor() as cur:
        cur.execute(sql + " ORDER BY h.fecha_hora DESC, h.id_historial DESC LIMIT 200", datos)
        registros = cur.fetchall()
    return render_template("historial.html", registros=registros,
                           entidades=entidades, entidad=entidad)