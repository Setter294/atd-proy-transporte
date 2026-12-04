"""Servidor del mapa.

De momento solo hace una cosa: cuando el navegador pide la página principal ("/"),
le devuelve el fichero static/index.html, que es el que dibuja el mapa.

Ejecutar desde la RAÍZ del repo (no desde mapa/):
    uvicorn mapa.api:app --reload
y abrir en el navegador:  http://localhost:8000
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Carpeta donde está este fichero (mapa/). Así las rutas funcionan se ejecute desde donde se ejecute.
CARPETA = Path(__file__).parent

app = FastAPI(title="Mapa de transporte")

# Todo lo que haya en mapa/static/ se sirve tal cual en /static/... (más adelante: CSS, JS, iconos).
app.mount("/static", StaticFiles(directory=CARPETA / "static"), name="static")


@app.get("/")
def pagina_principal():
    """La página del mapa."""
    return FileResponse(CARPETA / "static" / "index.html")
