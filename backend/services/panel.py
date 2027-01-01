from datetime import date

from ..blueprints.convenios import actualizar_estados
from ..db import get_connection

META_ANUAL = 3


def datos_panel():
    hoy = date.today()
    with get_connection() as con, con.cursor() as cur:
        actualizar_estados(cur)
        con.commit()

        cur.execute("SELECT estado, COUNT(*) AS total FROM convenios GROUP BY estado")
        conteo = {f["estado"]: f["total"] for f in cur.fetchall()}

        cur.execute(
            "SELECT c.id_convenio, c.nombre_convenio, i.nombre AS institucion, "
            "c.fecha_termino, DATEDIFF(c.fecha_termino, CURDATE()) AS dias "
            "FROM convenios c "
            "LEFT JOIN instituciones i ON i.id_institucion = c.id_institucion "
            "WHERE c.estado = 'Por vencer' ORDER BY c.fecha_termino"
        )
        por_vencer = cur.fetchall()

        cur.execute(
            "SELECT a.id_actividad, a.nombre_actividad, a.anio, a.mes_programado, "
            "c.nombre_convenio, CASE "
            "WHEN a.estado = 'Ejecutada' THEN 'Sin verificador' "
            "WHEN a.anio = %s AND a.mes_programado = %s THEN 'Programada este mes' "
            "ELSE 'Atrasada' END AS situacion "
            "FROM actividades a JOIN convenios c ON c.id_convenio = a.id_convenio "
            "LEFT JOIN oficios_actividades o ON o.id_actividad = a.id_actividad "
            "WHERE (a.estado = 'Programada' AND (a.anio < %s OR (a.anio = %s AND a.mes_programado <= %s))) "
            "OR (a.estado = 'Ejecutada' AND o.id_oficio IS NULL) "
            "ORDER BY a.anio, a.mes_programado",
            (hoy.year, hoy.month, hoy.year, hoy.year, hoy.month),
        )
        alertas = cur.fetchall()

        cur.execute(
            "SELECT COUNT(*) AS total FROM actividades "
            "WHERE anio = %s AND estado = 'Ejecutada' AND apoyo_gestion_asistencial = 1",
            (hoy.year,),
        )
        ejecutadas = cur.fetchone()["total"]
        cur.execute(
            "SELECT estado, COUNT(*) AS total FROM actividades "
            "WHERE anio = %s GROUP BY estado",
            (hoy.year,),
        )
        por_estado = {f["estado"]: f["total"] for f in cur.fetchall()}

    cumplimiento = min(ejecutadas / META_ANUAL, 1) * 100
    return {
        "anio": hoy.year,
        "conteo": conteo,
        "por_vencer": por_vencer,
        "alertas": alertas,
        "ejecutadas": ejecutadas,
        "meta": META_ANUAL,
        "cumplimiento": f"{cumplimiento:.1f}".replace(".", ","),
        "por_estado": por_estado,
    }