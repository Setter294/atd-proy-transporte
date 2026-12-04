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

import filtrado                        # el filtrado del repo, sin tocarlo
from Valencia import valencia          # el módulo del repo, sin tocarlo
from mapa import paradas_gtfs          # paradas de bus: stops.txt del GTFS de la EMT
from mapa import paradas_metro         # estaciones de metro: API de FGV (con copia en disco)
from mapa import cache                 # caché en memoria y 1 petición por segundo a cada fuente

CARPETA = Path(__file__).parent
CADUCIDAD_BICIS = 60          # segundos
CADUCIDAD_LLEGADAS = 30       # segundos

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
            return cache.obtener("bici", CADUCIDAD_BICIS, pedir_bicis)
        except Exception as error:     # sin conexión, tiempo agotado...
            print("Valenbisi ha fallado:", error)
            raise HTTPException(status_code=503, detail="Valenbisi no responde ahora mismo")

    if tipo in PARADAS_FIJAS:
        return PARADAS_FIJAS[tipo]

    raise HTTPException(status_code=404, detail=f"Tipo desconocido: {tipo}")

@app.get("/api/info/{tipo}/{id_parada}")
def info(tipo: str, id_parada: str):
    """Próximas llegadas a una parada de bus o estación de metro, en tiempo real."""
    if tipo not in ["bus", "metro"]:
        raise HTTPException(status_code=404, detail=f"Tipo sin tiempo real: {tipo}")
    try:
        return cache.obtener(f"{tipo}:{id_parada}", CADUCIDAD_LLEGADAS,
                             lambda: pedir_llegadas(tipo, id_parada))
    except Exception as error:          # la fuente no contesta, respuesta rara...
        print(f"Tiempo real de {tipo} {id_parada} ha fallado:", error)
        raise HTTPException(status_code=503, detail="No hay datos en tiempo real ahora mismo")

def pedir_bicis():
    cache.turno("valenbisi")
    return valencia.valenbisi()


def pedir_llegadas(tipo, id_parada):
    if tipo == "bus":
        cache.turno("emt")
        datos = valencia.emt(id_parada)
        incidencias = []
    else:
        cache.turno("fgv")
        datos, incidencias = valencia.metro([int(id_parada)])

    # Algunos trenes vienen sin destino (null)
    for d in datos:
        d["destino"] = d.get("destino") or "Sin destino"

    # El mismo filtrado que usa main.py: líneas, destinos y minutos con el mismo formato.
    tabla = filtrado.llegadas(datos, "Valencia", tipo)
    return {
        "llegadas": tabla[["linea", "destino", "minutos"]].head(8).to_dict(orient="records"),
        "incidencias": list(dict.fromkeys(incidencias)),
    }