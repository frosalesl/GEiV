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

    flash("Institución guardada.", "ok")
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

def actualizar_estados(cur):
    cur.execute(
        "UPDATE convenios SET estado = CASE "
        "WHEN fecha_termino < CURDATE() THEN 'Vencido' "
        "WHEN fecha_termino <= CURDATE() + INTERVAL 70 DAY THEN 'Por vencer' "
        "ELSE 'Vigente' END WHERE estado <> 'Cerrado'")


@convenios.get("/convenios")
@requiere_rol("Gestor", "Administrador", "Visualizador de Subrogancia")
def lista_convenios():
    filtros = {
        "institucion": request.args.get("institucion", type=int),
        "estado": request.args.get("estado", ""),
        "anio": request.args.get("anio", type=int),
    }
    sql = ("SELECT c.*, i.nombre AS institucion FROM convenios c "
           "JOIN instituciones i ON i.id_institucion = c.id_institucion WHERE 1 = 1")
    datos = []
    if filtros["institucion"]:
        sql += " AND c.id_institucion = %s"
        datos.append(filtros["institucion"])
    if filtros["estado"]:
        sql += " AND c.estado = %s"
        datos.append(filtros["estado"])
    if filtros["anio"]:
        sql += " AND %s BETWEEN YEAR(c.fecha_inicio) AND YEAR(c.fecha_termino)"
        datos.append(filtros["anio"])
    with get_connection() as con, con.cursor() as cur:
        actualizar_estados(cur)
        con.commit()
        cur.execute(sql + " ORDER BY c.fecha_termino", datos)
        lista = cur.fetchall()
        cur.execute("SELECT id_institucion, nombre FROM instituciones ORDER BY nombre")
        opciones = cur.fetchall()
    return render_template("convenios.html", convenios=lista, instituciones=opciones,
                           filtros=filtros, estados=["Vigente", "Por vencer", "Vencido", "Cerrado"])


@convenios.post("/convenios")
@requiere_rol("Gestor", "Administrador")
def guardar_convenio():
    f = request.form
    if f.get("token") != session.get("token"):
        abort(400)
    campos = ["id_institucion", "nombre_convenio", "fecha_firma", "fecha_inicio", "fecha_termino",
              "numero_resolucion_aprobacion", "fecha_resolucion_aprobacion"]
    d = {c: f.get(c, "").strip() or None for c in campos}
    if not all(d[c] for c in campos if c != "fecha_firma"):
        flash("Completa los campos obligatorios.")
    elif d["fecha_termino"] < d["fecha_inicio"]:
        flash("La fecha de término no puede ser anterior a la de inicio.")
    else:
        with get_connection() as con, con.cursor() as cur:
            cur.execute(
                f"INSERT INTO convenios ({', '.join(campos)}) VALUES ({', '.join(['%s'] * 7)})",
                [d[c] for c in campos])
            nuevo = cur.lastrowid
            actualizar_estados(cur)
            cur.execute(
                "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
                "id_registro_afectado, descripcion) VALUES (%s, 'CREAR', 'convenios', %s, %s)",
                (session["id_usuario"], nuevo, f"Convenio {d['nombre_convenio']}"[:255]))
            con.commit()
        flash("Convenio registrado.", "ok")
    return redirect(url_for("convenios.lista_convenios"))

TIPOS_CAMBIO = ["Modificación", "Renovación", "Cierre por vencimiento", "Término anticipado"]


@convenios.get("/convenios/<int:id_convenio>")
@requiere_rol("Gestor", "Administrador", "Visualizador de Subrogancia")
def detalle_convenio(id_convenio):
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT c.*, i.nombre AS institucion FROM convenios c "
            "JOIN instituciones i ON i.id_institucion = c.id_institucion "
            "WHERE c.id_convenio = %s", (id_convenio,))
        convenio = cur.fetchone()
        if not convenio:
            abort(404)
        cur.execute(
            "SELECT * FROM actualizaciones_convenios WHERE id_convenio = %s "
            "ORDER BY fecha_registro DESC", (id_convenio,))
        historial = cur.fetchall()
    return render_template("convenio.html", c=convenio, historial=historial, tipos=TIPOS_CAMBIO)


@convenios.post("/convenios/<int:id_convenio>")
@requiere_rol("Gestor", "Administrador")
def actualizar_convenio(id_convenio):
    f = request.form
    if f.get("token") != session.get("token"):
        abort(400)
    tipo = f.get("tipo_actualizacion")
    inicio = f.get("nueva_fecha_inicio") or None
    termino = f.get("nueva_fecha_termino") or None
    numero = f.get("numero_resolucion", "").strip()
    fecha = f.get("fecha_resolucion")
    nombre = f.get("nombre_convenio", "").strip()
    volver = redirect(url_for("convenios.detalle_convenio", id_convenio=id_convenio))
    if tipo not in TIPOS_CAMBIO or not (numero and fecha):
        flash("Indica el tipo, el número y la fecha de la resolución.")
        return volver
    if tipo != "Modificación" and not termino:
        flash("Indica la fecha de término.")
        return volver

    with get_connection() as con, con.cursor() as cur:
        cur.execute("SELECT * FROM convenios WHERE id_convenio = %s FOR UPDATE", (id_convenio,))
        c = cur.fetchone()
        if not c or c["estado"] == "Cerrado":
            flash("El convenio no existe o ya está cerrado.")
            return volver
        cierre = tipo in ("Cierre por vencimiento", "Término anticipado")
        nuevo_inicio = str(c["fecha_inicio"])
        if tipo == "Modificación" and inicio:
            nuevo_inicio = inicio
        nuevo_termino = termino or str(c["fecha_termino"])
        if nuevo_termino < nuevo_inicio:
            flash("La fecha de término no puede ser anterior a la de inicio.")
            return volver
        if tipo == "Renovación" and nuevo_termino <= str(c["fecha_termino"]):
            flash("La renovación debe extender la fecha de término.")
            return volver
        cur.execute(
            "INSERT INTO actualizaciones_convenios (id_convenio, tipo_actualizacion, "
            "nueva_fecha_inicio, nueva_fecha_termino, numero_resolucion, fecha_resolucion, "
            "observaciones) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (id_convenio, tipo, inicio, termino, numero, fecha,
             f.get("observaciones", "").strip() or None))
        cur.execute(
            "UPDATE convenios SET nombre_convenio=%s, fecha_inicio=%s, fecha_termino=%s, "
            "estado=%s WHERE id_convenio=%s",
            (nombre if tipo == "Modificación" and nombre else c["nombre_convenio"],
             nuevo_inicio, nuevo_termino, "Cerrado" if cierre else c["estado"], id_convenio))
        if cierre:
            cur.execute(
                "UPDATE actividades SET estado = 'No ejecutada' "
                "WHERE id_convenio = %s AND estado = 'Programada'", (id_convenio,))
        actualizar_estados(cur)
        cur.execute(
            "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
            "id_registro_afectado, descripcion) VALUES (%s, %s, 'convenios', %s, %s)",
            (session["id_usuario"], "CERRAR" if cierre else "EDITAR", id_convenio,
             f"{tipo}. Vigencia anterior: {c['fecha_inicio']} a {c['fecha_termino']}"))
        con.commit()
    flash("Convenio actualizado.", "ok")
    return volver

@convenios.post("/convenios/<int:id_convenio>/eliminar")
@requiere_rol("Gestor", "Administrador")
def eliminar_convenio(id_convenio):
    if request.form.get("token") != session.get("token"):
        abort(400)
    try:
        with get_connection() as con, con.cursor() as cur:
            if cur.execute("DELETE FROM convenios WHERE id_convenio = %s", (id_convenio,)):
                cur.execute(
                    "INSERT INTO historial_cambios (id_usuario, accion, entidad_afectada, "
                    "id_registro_afectado, descripcion) VALUES (%s, 'ELIMINAR', 'convenios', %s, %s)",
                    (session["id_usuario"], id_convenio, "Elimina convenio"))
                con.commit()
                flash("Convenio eliminado.")
    except pymysql.err.IntegrityError:
        flash("No se puede eliminar: tiene actualizaciones o actividades. Usa el cierre.")
    return redirect(url_for("convenios.lista_convenios"))