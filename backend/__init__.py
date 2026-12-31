import os
import importlib
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template

from .blueprints.auth import auth
from .blueprints.admin import admin
from .blueprints.perfil import perfil
from .db import get_connection

try:
    actividades = importlib.import_module(".blueprints.actividades", __package__).actividades
except (ImportError, AttributeError):
    actividades = None

try:
    convenios = importlib.import_module(".blueprints.convenios", __package__).convenios
except (ImportError, AttributeError):
    convenios = None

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