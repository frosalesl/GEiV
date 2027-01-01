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
    anio_actual = date.today().year
    filtros = {
        "anio": request.args.get("anio", type=int),
        "convenio": request.args.get("convenio", type=int),
        "institucion": request.args.get("institucion", type=int),
        "estado": request.args.get("estado", ""),
        "apoyo": request.args.get("apoyo", ""),
    }
    sql = ("SELECT a.*, c.nombre_convenio FROM actividades a "
           "JOIN convenios c ON c.id_convenio = a.id_convenio WHERE 1 = 1")
    datos = []
    if filtros["anio"]:
        sql += " AND a.anio = %s"
        datos.append(filtros["anio"])
    if filtros["convenio"]:
        sql += " AND a.id_convenio = %s"
        datos.append(filtros["convenio"])
    if filtros["institucion"]:
        sql += " AND c.id_institucion = %s"
        datos.append(filtros["institucion"])
    if filtros["estado"]:
        sql += " AND a.estado = %s"
        datos.append(filtros["estado"])
    if filtros["apoyo"] in ("0", "1"):
        sql += " AND a.apoyo_gestion_asistencial = %s"
        datos.append(int(filtros["apoyo"]))
    with get_connection() as con, con.cursor() as cur:
        cur.execute(sql + " ORDER BY a.anio DESC, a.mes_programado, a.nombre_actividad", datos)
        filas = cur.fetchall()
        cur.execute("SELECT id_convenio, nombre_convenio, estado FROM convenios ORDER BY nombre_convenio")
        convenios = cur.fetchall()
        cur.execute("SELECT id_institucion, nombre FROM instituciones ORDER BY nombre")
        instituciones = cur.fetchall()
        cur.execute("SELECT DISTINCT anio FROM actividades ORDER BY anio DESC")
        anios_db = [row["anio"] for row in cur.fetchall()]
    anios = sorted(set(anios_db + [anio_actual]), reverse=True)
    return render_template(
        "actividades.html",
        actividades=filas,
        convenios=convenios,
        instituciones=instituciones,
        meses=MESES,
        anios=anios,
        anio_defecto=filtros["anio"] or anio_actual,
        filtros=filtros,
    )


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


@actividades.get("/actividades/<int:id_actividad>")
@requiere_rol("Gestor", "Administrador", "Visualizador de Subrogancia")
def detalle(id_actividad):
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT a.*, c.nombre_convenio, i.nombre AS nombre_institucion "
            "FROM actividades a "
            "JOIN convenios c ON c.id_convenio = a.id_convenio "
            "LEFT JOIN instituciones i ON i.id_institucion = c.id_institucion "
            "WHERE a.id_actividad = %s",
            (id_actividad,),
        )
        a = cur.fetchone()
        if not a:
            abort(404)
        cur.execute("SELECT * FROM oficios_actividades WHERE id_actividad = %s", (id_actividad,))
        oficio = cur.fetchone()
    return render_template("actividad.html", a=a, oficio=oficio, meses=MESES)


@actividades.post("/actividades/<int:id_actividad>")
@requiere_rol("Gestor", "Administrador")
def actualizar(id_actividad):
    f = request.form
    if f.get("token") != session.get("token"):
        abort(400)
    accion = f.get("accion")
    numero = f.get("numero", "").strip()
    fecha = f.get("fecha")
    volver = redirect(url_for("actividades.detalle", id_actividad=id_actividad))
    if accion not in ("autorizar", "cerrar", "oficio") or not (numero and fecha):
        flash("Indica el número y la fecha.")
        return volver

    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT estado, apoyo_gestion_asistencial FROM actividades "
            "WHERE id_actividad = %s FOR UPDATE",
            (id_actividad,),
        )
        a = cur.fetchone()
        if not a:
            abort(404)
        if accion == "oficio":
            if a["estado"] != "Ejecutada":
                flash("El oficio solo corresponde a actividades ejecutadas.")
                return volver
            if not a["apoyo_gestion_asistencial"]:
                flash("El oficio de agradecimiento solo aplica a actividades en apoyo a la gestión asistencial.")
                return volver
            cur.execute(
                "INSERT INTO oficios_actividades (id_actividad, numero_oficio, fecha_oficio) "
                "VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE "
                "numero_oficio = %s, fecha_oficio = %s",
                (id_actividad, numero, fecha, numero, fecha))
            mensaje = "Oficio guardado."
        elif a["estado"] != "Programada":
            flash("La actividad ya está cerrada.")
            return volver
        elif accion == "autorizar":
            cur.execute(
                "UPDATE actividades SET numero_resolucion_autorizacion=%s, "
                "fecha_resolucion_autorizacion=%s WHERE id_actividad=%s",
                (numero, fecha, id_actividad))
            mensaje = "Autorización guardada."
        else:
            estado = f.get("estado")
            ejecucion = f.get("fecha_ejecucion") or None
            if estado not in ("Ejecutada", "No ejecutada"):
                flash("Indica si fue ejecutada o no.")
                return volver
            if estado == "Ejecutada" and not ejecucion:
                flash("Indica la fecha de ejecución.")
                return volver
            oficio = f.get("numero_oficio", "").strip()
            fecha_oficio = f.get("fecha_oficio") or None
            if not a["apoyo_gestion_asistencial"] and (oficio or fecha_oficio):
                flash("El oficio de agradecimiento solo aplica a actividades en apoyo a la gestión asistencial.")
                return volver
            if estado == "Ejecutada" and bool(oficio) != bool(fecha_oficio):
                flash("El oficio necesita número y fecha.")
                return volver
            if estado == "Ejecutada" and a["apoyo_gestion_asistencial"] and oficio:
                cur.execute(
                    "INSERT INTO oficios_actividades (id_actividad, numero_oficio, fecha_oficio) "
                    "VALUES (%s, %s, %s)", (id_actividad, oficio, fecha_oficio))
            cur.execute(
                "UPDATE actividades SET estado=%s, fecha_ejecucion=%s, "
                "numero_resolucion_cierre=%s, fecha_resolucion_cierre=%s WHERE id_actividad=%s",
                (estado, ejecucion if estado == "Ejecutada" else None, numero, fecha, id_actividad))
            mensaje = "Actividad cerrada."
        registrar(cur, "CERRAR" if accion == "cerrar" else "EDITAR", id_actividad, mensaje)
        con.commit()
    flash(mensaje, "ok")
    return volver