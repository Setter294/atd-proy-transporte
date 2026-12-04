from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

CARPETA = Path(__file__).parent

app = FastAPI(title="Mapa de transporte")

app.mount("/static", StaticFiles(directory=CARPETA / "static"), name="static")


@app.get("/")
def pagina_principal():
    """La página del mapa."""
    return FileResponse(CARPETA / "static" / "index.html")
