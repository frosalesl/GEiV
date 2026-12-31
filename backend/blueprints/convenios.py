import pymysql
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..authz import requiere_rol
from ..db import get_connection

convenios = Blueprint("convenios", __name__)

TIPOS = ["Universidad", "Instituto profesional", "Centro de salud", "Fundación", "Otro"]


@convenios.get("/instituciones")
@requiere_rol("Gestor", "Administrador")
def instituciones():
    with get_connection() as con, con.cursor() as cur:
        cur.execute("SELECT * FROM instituciones ORDER BY nombre")
        lista = cur.fetchall()
    editar = request.args.get("editar", type=int)
    actual = next((i for i in lista if i["id_institucion"] == editar), None)
    return render_template("instituciones.html", instituciones=lista, actual=actual, tipos=TIPOS)


@convenios.post("/instituciones")
@requiere_rol("Gestor", "Administrador")
def guardar_institucion():
    f = request.form
    if f.get("token") != session.get("token"):
        abort(400)
    id_institucion = f.get("id_institucion", type=int)
    campos = ["nombre", "tipo_institucion", "nombre_contacto", "correo_contacto", "telefono_contacto"]
    datos = [f.get(c, "").strip() for c in campos]
    if not all(datos[:4]) or datos[1] not in TIPOS:
        flash("Completa los campos obligatorios.")
        return redirect(url_for("convenios.instituciones", editar=id_institucion))
    datos[4] = datos[4] or None

    with get_connection() as con, con.cursor() as cur:
        if id_institucion:
            cur.execute(
                "UPDATE instituciones SET nombre=%s, tipo_institucion=%s, nombre_contacto=%s, "
                "correo_contacto=%s, telefono_contacto=%s WHERE id_institucion=%s",
                datos + [id_institucion])
            accion, afectado = "EDITAR", id_institucion
        else:
            cur.execute(
                "INSERT INTO instituciones (nombre, tipo_institucion, nombre_contacto, "
                "correo_contacto, telefono_contacto) VALUES (%s, %s, %s, %s, %s)", datos)
            accion, afectado = "CREAR", cur.lastrowid
        cur.execute(
            "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
            "id_registro_afectado, descripcion) VALUES (%s, %s, 'instituciones', %s, %s)",
            (session["id_usuario"], accion, afectado, f"Institución {datos[0]}"))
        con.commit()

    flash("Institución guardada.")
    return redirect(url_for("convenios.instituciones"))

@convenios.post("/instituciones/<int:id_institucion>/eliminar")
@requiere_rol("Gestor", "Administrador")
def eliminar_institucion(id_institucion):
    if request.form.get("token") != session.get("token"):
        abort(400)
    try:
        with get_connection() as con, con.cursor() as cur:
            if cur.execute("DELETE FROM instituciones WHERE id_institucion = %s", (id_institucion,)):
                cur.execute(
                    "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
                    "id_registro_afectado, descripcion) VALUES (%s, 'ELIMINAR', 'instituciones', %s, %s)",
                    (session["id_usuario"], id_institucion, "Elimina institución"))
                con.commit()
                flash("Institución eliminada.")
    except pymysql.err.IntegrityError:
        flash("No se puede eliminar: tiene convenios asociados.")
    return redirect(url_for("convenios.instituciones"))