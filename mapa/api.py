"""Servidor del mapa.
Rutas:
  /                      -> la página del mapa (static/index.html)
  /api/paradas/bici      -> estaciones de Valenbisi, en tiempo real
  /api/paradas/bus       -> paradas de la EMT (del GTFS)
  /api/paradas/metro     -> estaciones de Metrovalencia (API de FGV)

"""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from Valencia import valencia
from mapa import paradas_gtfs
from mapa import paradas_metro

CARPETA = Path(__file__).parent

app = FastAPI(title="Mapa de transporte")
app.mount("/static", StaticFiles(directory=CARPETA / "static"), name="static")

# Las paradas de bus y metro casi no cambian: se leen UNA vez, al arrancar el servidor,
# y se guardan en memoria. Así cada petición no tiene que volver a leerlas.
LECTORES = {
    "bus": lambda: paradas_gtfs.leer_paradas("bus"),
    "metro": paradas_metro.leer_estaciones,
}
PARADAS_FIJAS = {}
for tipo, leer in LECTORES.items():
    try:
        PARADAS_FIJAS[tipo] = leer()
        print(f"{tipo}: {len(PARADAS_FIJAS[tipo])} paradas cargadas")
    except Exception as error: 
        print(f"No se han podido cargar las paradas de {tipo}:", error)
        PARADAS_FIJAS[tipo] = []


@app.get("/")
def pagina_principal():
    """La página del mapa."""
    return FileResponse(CARPETA / "static" / "index.html")


@app.get("/api/paradas/{tipo}")
def paradas(tipo: str):
    """Paradas de un tipo: bici (en tiempo real), bus o metro."""
    if tipo == "bici":
        try:
            return valencia.valenbisi()
        except Exception as error:     # sin conexión, tiempo agotado...
            print("Valenbisi ha fallado:", error)
            raise HTTPException(status_code=503, detail="Valenbisi no responde ahora mismo")

    if tipo in PARADAS_FIJAS:
        return PARADAS_FIJAS[tipo]

    raise HTTPException(status_code=404, detail=f"Tipo desconocido: {tipo}")