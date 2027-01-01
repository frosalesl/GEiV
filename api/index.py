import os
from flask import send_from_directory
from backend import create_app

app = create_app()


@app.route("/favicon.ico")
def favicon():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    img_dir = os.path.join(base_dir, "frontend", "static", "img")
    return send_from_directory(img_dir, "Cruz GEiV.png", mimetype="image/png")