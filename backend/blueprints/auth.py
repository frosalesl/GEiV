import secrets

import click
from flask import Blueprint, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..authz import requiere_rol
from ..db import get_connection

try:
    from importlib import import_module

    datos_panel = import_module(
        f"{__package__.rsplit('.', 1)[0]}.services.panel"
    ).datos_panel
except ImportError:
    datos_panel = None

auth = Blueprint("auth", __name__, cli_group=None)


@auth.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form.get("token") != session.get("token"):
            error = "La página expiró. Intenta otra vez."
        else:
            error = validar(request.form["usuario"], request.form["clave"])
            if error is None:
                return redirect(url_for("auth.panel"))
    session.setdefault("token", secrets.token_hex(16))
    return render_template("login.html", error=error)


def validar(usuario, clave):
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT u.*, r.nombre_rol, u.bloqueado_hasta > NOW() AS bloqueado "
            "FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol "
            "WHERE u.nombre_usuario = %s AND u.estado = 'Activo'",
            (usuario,))
        u = cur.fetchone()
        if u and u["bloqueado"]:
            return "Cuenta bloqueada. Intenta en 15 minutos."
        if not u or not check_password_hash(u["contrasena_hash"], clave):
            if u:
                cur.execute(
                    "UPDATE usuarios SET "
                    "bloqueado_hasta = IF(intentos_fallidos + 1 >= 5, NOW() + INTERVAL 15 MINUTE, NULL), "
                    "intentos_fallidos = IF(intentos_fallidos + 1 >= 5, 0, intentos_fallidos + 1) "
                    "WHERE id_usuario = %s", (u["id_usuario"],))
                con.commit()
            return "Usuario o contraseña incorrectos."
        cur.execute(
            "UPDATE usuarios SET intentos_fallidos = 0, bloqueado_hasta = NULL "
            "WHERE id_usuario = %s", (u["id_usuario"],))
        cur.execute(
            "INSERT INTO historial_cambios "
            "(id_usuario, accion, entidad_afectada, id_registro_afectado, descripcion) "
            "VALUES (%s, 'LOGIN', 'usuarios', %s, 'Inicio de sesión')",
            (u["id_usuario"], u["id_usuario"]))
        con.commit()
    session.clear()
    session.permanent = True
    session["id_usuario"] = u["id_usuario"]
    session["nombre"] = u["nombre"]
    session["rol"] = u["nombre_rol"]
    session["token"] = secrets.token_hex(16)
    return None


@auth.get("/panel")
@requiere_rol()
def panel():
    if session["rol"] == "Visualizador de Control de Gestión":
        return redirect(url_for("control.consulta"))
    return render_template("panel.html", **datos_panel())


@auth.post("/salir")
def salir():
    if request.form.get("token") == session.get("token"):
        session.clear()
    return redirect(url_for("auth.login"))


@auth.cli.command("crear-admin")
@click.option("--nombre", prompt="Nombre")
@click.option("--correo", prompt="Correo")
@click.option("--usuario", prompt="Usuario")
@click.password_option("--clave", prompt="Contraseña")
def crear_admin(nombre, correo, usuario, clave):
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "INSERT INTO usuarios (id_rol, nombre, correo, nombre_usuario, contrasena_hash) "
            "SELECT id_rol, %s, %s, %s, %s FROM roles WHERE nombre_rol = 'Administrador'",
            (nombre, correo, usuario, generate_password_hash(clave)))
        con.commit()
    click.echo("Administrador creado.")