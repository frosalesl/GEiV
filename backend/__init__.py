from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, render_template

from .db import get_connection

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


def create_app():
    load_dotenv()
    app = Flask(
        __name__,
        template_folder=str(FRONTEND / "templates"),
        static_folder=str(FRONTEND / "static"),
    )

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