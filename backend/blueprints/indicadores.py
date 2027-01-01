from datetime import date

from flask import Blueprint, render_template, request

from ..authz import requiere_rol
from ..db import get_connection
from ..services.panel import META_ANUAL
from .actividades import MESES

indicadores = Blueprint("indicadores", __name__)


@indicadores.get("/indicadores")
@requiere_rol("Gestor", "Administrador", "Visualizador de Subrogancia")
def detalle():
    anio = request.args.get("anio", date.today().year, type=int)
    with get_connection() as con, con.cursor() as cur:
        cur.execute(
            "SELECT a.mes_programado, a.estado, a.apoyo_gestion_asistencial AS apoyo, "
            "o.id_oficio FROM actividades a "
            "LEFT JOIN oficios_actividades o ON o.id_actividad = a.id_actividad "
            "WHERE a.anio = %s", (anio,))
        filas = cur.fetchall()

    def resumir(grupo):
        con_v = sum(1 for f in grupo if f["estado"] == "Ejecutada" and f["id_oficio"])
        sin_v = sum(1 for f in grupo if f["estado"] == "Ejecutada" and not f["id_oficio"])
        total = len(grupo)
        return {"total": total, "con": con_v, "sin": sin_v, "pendientes": total - con_v - sin_v,
                "porcentaje": round(con_v * 100 / total) if total else 0}

    meses = []
    for numero, nombre in enumerate(MESES, start=1):
        grupo = [f for f in filas if f["mes_programado"] == numero]
        if grupo:
            meses.append({"nombre": nombre, **resumir(grupo)})

    ejecutadas = sum(1 for f in filas if f["apoyo"] and f["estado"] == "Ejecutada")
    cumplimiento = min(ejecutadas / META_ANUAL, 1) * 100
    return render_template("indicadores.html", anio=anio, resumen=resumir(filas), meses=meses,
                           ejecutadas=ejecutadas, meta=META_ANUAL, avance=round(cumplimiento, 1),
                           cumplimiento=f"{cumplimiento:.1f}".replace(".", ","))