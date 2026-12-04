from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI, HTTPException

from Valencia import valencia

CARPETA = Path(__file__).parent

app = FastAPI(title="Mapa de transporte")
app.mount("/static", StaticFiles(directory=CARPETA / "static"), name="static")


@app.get("/")
def pagina_principal():
    """La página del mapa."""
    return FileResponse(CARPETA / "static" / "index.html")

@app.get("/api/paradas")
def paradas():
    try:
        return valencia.valenbisi()
    except Exception as error:          # sin conexión, tiempo agotado...
        print("Valenbisi ha fallado:", error)
        raise HTTPException(status_code=503, detail="Valenbisi no responde ahora mismo")