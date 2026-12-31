from datetime import date

from flask import Blueprint, render_template, request

from ..authz import requiere_rol
from ..db import get_connection
from ..services.panel import META_ANUAL

control = Blueprint("control", __name__)


@control.get("/control-gestion")
@requiere_rol("Visualizador de Control de Gestión")
def consulta():
    anio = request.args.get("anio", date.today().year, type=int)
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT a.nombre_actividad, a.mes_programado, a.estado, "
            "o.numero_oficio, o.fecha_oficio FROM actividades a "
            "LEFT JOIN oficios_actividades o ON o.id_actividad = a.id_actividad "
            "WHERE a.apoyo_gestion_asistencial = 1 AND a.anio = %s "
            "ORDER BY a.mes_programado, a.nombre_actividad", (anio,))
        filas = cur.fetchall()
    ejecutadas = sum(1 for f in filas if f["estado"] == "Ejecutada")
    return render_template("control.html", actividades=filas, anio=anio,
                           ejecutadas=ejecutadas, meta=META_ANUAL)