import os
import smtplib
import ssl
from email.message import EmailMessage

import certifi

from ..blueprints.convenios import actualizar_estados
from ..db import get_connection


def enviar_alertas():
    with get_connection() as con, con.cursor() as cur:
        actualizar_estados(cur)
        con.commit()
        cur.execute(
            "SELECT nombre_convenio, fecha_termino, "
            "DATEDIFF(fecha_termino, CURDATE()) AS dias FROM convenios "
            "WHERE estado = 'Por vencer' ORDER BY fecha_termino")
        por_vencer = cur.fetchall()
        cur.execute(
            "SELECT u.correo FROM usuarios u JOIN roles r ON r.id_rol = u.id_rol "
            "WHERE u.estado = 'Activo' AND r.nombre_rol IN ('Gestor', 'Administrador')")
        correos = [f["correo"] for f in cur.fetchall()]

    if not por_vencer or not correos:
        return 0

    remitente = os.getenv("MAIL_USER")
    mensaje = EmailMessage()
    mensaje["Subject"] = f"GEiV: {len(por_vencer)} convenio(s) por vencer"
    mensaje["From"] = remitente
    mensaje["To"] = remitente
    mensaje["Bcc"] = ", ".join(correos)
    lineas = [
        f"- {c['nombre_convenio']}: vence el {c['fecha_termino']:%d-%m-%Y} ({c['dias']} días)"
        for c in por_vencer
    ]
    mensaje.set_content("Convenios que vencen en los próximos 70 días:\n\n" + "\n".join(lineas))

    contexto = ssl.create_default_context(cafile=certifi.where())
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=contexto, timeout=20) as servidor:
        servidor.login(remitente, os.getenv("MAIL_PASSWORD"))
        servidor.send_message(mensaje)
    return len(por_vencer)