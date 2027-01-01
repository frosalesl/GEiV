import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template

from .blueprints.actividades import actividades
from .blueprints.admin import admin
from .blueprints.auth import auth
from .blueprints.control import control
from .blueprints.convenios import convenios
from .blueprints.perfil import perfil
from .db import get_connection
from .blueprints.alertas import alertas
from .blueprints.indicadores import indicadores

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def create_app():
    load_dotenv()
    app = Flask(
        __name__,
        template_folder=str(FRONTEND / "templates"),
        static_folder=str(FRONTEND / "static"),
    )
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=30)

    app.register_blueprint(auth)
    app.register_blueprint(admin)
    app.register_blueprint(perfil)
    app.register_blueprint(convenios)
    app.register_blueprint(actividades)
    app.register_blueprint(control)
    app.register_blueprint(alertas)
    app.register_blueprint(indicadores)

    @app.get("/")
    def inicio():
        return render_template("home.html")

    @app.get("/salud")
    def salud():
        with get_connection() as con, con.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM roles")
            total = cur.fetchone()["total"]
        return {"base_de_datos": "conectada", "roles": total}

    return app