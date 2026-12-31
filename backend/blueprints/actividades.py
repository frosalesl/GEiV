from datetime import date

import pymysql
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from ..authz import requiere_rol
from ..db import get_connection

actividades = Blueprint("actividades", __name__)

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio",
         "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def registrar(cur, accion, id_actividad, texto):
    cur.execute(
        "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
        "id_registro_afectado, descripcion) VALUES (%s, %s, 'actividades', %s, %s)",
        (session["id_usuario"], accion, id_actividad, texto[:255]))


@actividades.get("/actividades")
@requiere_rol("Gestor", "Administrador", "Visualizador de Subrogancia")
def lista():
    id_convenio = request.args.get("convenio", type=int)
    anio = request.args.get("anio", date.today().year, type=int)
    sql = ("SELECT a.*, c.nombre_convenio FROM actividades a "
           "JOIN convenios c ON c.id_convenio = a.id_convenio WHERE a.anio = %s")
    datos = [anio]
    if id_convenio:
        sql += " AND a.id_convenio = %s"
        datos.append(id_convenio)
    with get_connection() as con, con.cursor() as cur:
        cur.execute(sql + " ORDER BY a.mes_programado, a.nombre_actividad", datos)
        filas = cur.fetchall()
        cur.execute("SELECT id_convenio, nombre_convenio, estado FROM convenios ORDER BY nombre_convenio")
        convenios = cur.fetchall()
    return render_template("actividades.html", actividades=filas, convenios=convenios,
                           meses=MESES, anio=anio, id_convenio=id_convenio)


@actividades.post("/actividades")
@requiere_rol("Gestor", "Administrador")
def programar():
    f = request.form
    if f.get("token") != session.get("token"):
        abort(400)
    id_convenio = f.get("id_convenio", type=int)
    nombre = f.get("nombre_actividad", "").strip()
    anio = f.get("anio", type=int)
    mes = f.get("mes_programado", type=int)
    apoyo = f.get("apoyo") == "1"
    numero = f.get("numero_resolucion_autorizacion", "").strip() or None
    fecha = f.get("fecha_resolucion_autorizacion") or None
    if not (id_convenio and nombre and anio and 2000 <= anio <= 2100 and mes and 1 <= mes <= 12):
        flash("Completa los campos obligatorios.")
        return redirect(url_for("actividades.lista"))
    with get_connection() as con, con.cursor() as cur:
        cur.execute("SELECT estado FROM convenios WHERE id_convenio = %s", (id_convenio,))
        c = cur.fetchone()
        if not c or c["estado"] == "Cerrado":
            flash("No se pueden programar actividades en ese convenio.")
            return redirect(url_for("actividades.lista"))
        cur.execute(
            "INSERT INTO actividades (id_convenio, nombre_actividad, anio, mes_programado, "
            "apoyo_gestion_asistencial, numero_resolucion_autorizacion, "
            "fecha_resolucion_autorizacion) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (id_convenio, nombre, anio, mes, apoyo, numero, fecha))
        registrar(cur, "CREAR", cur.lastrowid, f"Actividad {nombre}")
        con.commit()
    flash("Actividad programada.", "ok")
    return redirect(url_for("actividades.lista", anio=anio, convenio=id_convenio))


@actividades.post("/actividades/<int:id_actividad>/eliminar")
@requiere_rol("Gestor", "Administrador")
def eliminar(id_actividad):
    if request.form.get("token") != session.get("token"):
        abort(400)
    try:
        with get_connection() as con, con.cursor() as cur:
            if cur.execute("DELETE FROM actividades WHERE id_actividad = %s AND estado = 'Programada'",
                           (id_actividad,)):
                registrar(cur, "ELIMINAR", id_actividad, "Elimina actividad")
                con.commit()
                flash("Actividad eliminada.")
            else:
                flash("Solo se eliminan actividades programadas.")
    except pymysql.err.IntegrityError:
        flash("No se puede eliminar: tiene un oficio asociado.")
    return redirect(url_for("actividades.lista"))