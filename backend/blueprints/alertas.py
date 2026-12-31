import os
import secrets

import click
from flask import Blueprint, abort, request

from ..services.alerts_service import enviar_alertas

alertas = Blueprint("alertas", __name__, cli_group=None)


@alertas.get("/api/cron")
def cron():
    secreto = os.getenv("CRON_SECRET")
    recibido = request.headers.get("Authorization", "")
    if not secreto or not secrets.compare_digest(recibido.encode(), f"Bearer {secreto}".encode()):
        abort(401)
    return {"convenios_avisados": enviar_alertas()}


@alertas.cli.command("enviar-alertas")
def comando():
    click.echo(f"Convenios avisados: {enviar_alertas()}")