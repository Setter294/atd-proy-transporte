from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import filtrado
from Barcelona import barcelona
from Madrid import madrid
from Valencia import valencia
from Tiempo import tiempo
from mapa import renfe
from mapa import cache
from mapa import gbfs
from mapa import paradas_valencia
from mapa import paradas_metro
from mapa import paradas_barcelona
from mapa import paradas_madrid

CARPETA = Path(__file__).parent
CIUDADES = ["valencia", "madrid", "barcelona"]

# Tiempo cada dato antes de volver a pedirlo 
CADUCIDAD_BICIS = 60                    # segundos
CADUCIDAD_LLEGADAS = 30                 # segundos
CADUCIDAD_POSICIONES = 24 * 3600        # 1 día
CADUCIDAD_TOKEN = 23 * 3600             # 24h
CADUCIDAD_TIEMPO = 10 * 60              # 10min
CADUCIDAD_TRENES = 15                   # 15s
CADUCIDAD_RECORRIDOS = 24 * 3600        # 1 día

app = FastAPI(title="Mapa de transporte")
app.mount("/static", StaticFiles(directory=CARPETA / "static"), name="static")


# bus y metro
# Clave: (ciudad, tipo).
LECTORES = {
    ("valencia", "bus"): lambda: paradas_valencia.leer_paradas("bus"),
    ("valencia", "metro"): paradas_metro.leer_estaciones,
    ("madrid", "bus"): paradas_madrid.leer_bus,
    ("madrid", "metro"): paradas_madrid.leer_metro,
    ("barcelona", "bus"): paradas_barcelona.leer_bus,
    ("barcelona", "metro"): paradas_barcelona.leer_metro,
}
PARADAS_FIJAS = {}
for (ciudad, tipo), leer in LECTORES.items():
    try:
        PARADAS_FIJAS[(ciudad, tipo)] = leer()
        print(f"{ciudad} {tipo}: {len(PARADAS_FIJAS[(ciudad, tipo)])} paradas cargadas")
    except Exception as error:
        print(f"No se han podido cargar las paradas de {ciudad} {tipo}:", error)
        PARADAS_FIJAS[(ciudad, tipo)] = []


# Rutas
@app.get("/")
def pagina_principal():
    """La página del mapa."""
    return FileResponse(CARPETA / "static" / "index.html")


@app.get("/api/{ciudad}/paradas/{tipo}")
def paradas(ciudad: str, tipo: str):
    """Paradas de un tipo en una ciudad: bici (en tiempo real), bus o metro."""
    if ciudad not in CIUDADES:
        raise HTTPException(status_code=404, detail=f"Ciudad desconocida: {ciudad}")

    if tipo == "bici":
        try:
            return cache.obtener(f"bici:{ciudad}", CADUCIDAD_BICIS, lambda: pedir_bicis(ciudad))
        except Exception as error:      # sin conexión, tiempo agotado, respuesta rara...
            print(f"Bicis de {ciudad} han fallado:", error)
            raise HTTPException(status_code=503, detail="Las bicis no responden ahora mismo")

    if tipo in ["bus", "metro"]:
        return PARADAS_FIJAS.get((ciudad, tipo), [])     # lista vacía si aún no hay datos

    raise HTTPException(status_code=404, detail=f"Tipo desconocido: {tipo}")

@app.get("/api/{ciudad}/tiempo")
def tiempo_ciudad(ciudad: str):
    """Temperatura y si llueve en la ciudad"""
    if ciudad not in CIUDADES:
        raise HTTPException(status_code=404, detail=f"Ciudad desconocida: {ciudad}")
    try:
        return cache.obtener(f"tiempo:{ciudad}", CADUCIDAD_TIEMPO, lambda: pedir_tiempo(ciudad))
    except Exception as error:
        print(f"Tiempo de {ciudad} ha fallado:", error)
        raise HTTPException(status_code=503, detail="No hay datos del tiempo ahora mismo")

@app.get("/api/renfe/trenes")
def trenes_renfe():
    """Trenes de Renfe que unen Valencia, Madrid y Barcelona, con su posición, retraso y paradas."""
    try:
        return cache.obtener("renfe:trenes", CADUCIDAD_TRENES, pedir_trenes)
    except Exception as error:
        print("Trenes de Renfe han fallado:", error)
        raise HTTPException(status_code=503, detail="Los trenes de Renfe no responden ahora mismo")

@app.get("/api/{ciudad}/info/{tipo}/{id_parada}")
def info(ciudad: str, tipo: str, id_parada: str):
    """Próximas llegadas a una parada de bus o estación de metro, en tiempo real."""
    if ciudad not in CIUDADES or tipo not in ["bus", "metro"]:
        raise HTTPException(status_code=404, detail=f"Sin tiempo real para {ciudad} {tipo}")
    try:
        return cache.obtener(f"{ciudad}:{tipo}:{id_parada}", CADUCIDAD_LLEGADAS,
                             lambda: pedir_llegadas(ciudad, tipo, id_parada))
    except Exception as error:          # la fuente no contesta, respuesta rara...
        print(f"Tiempo real de {ciudad} {tipo} {id_parada} ha fallado:", error)
        raise HTTPException(status_code=503, detail="No hay datos en tiempo real ahora mismo")


# Peticiones a las fuentes
# Solo cuando el caché no tiene el dato

def pedir_bicis(ciudad):
    cache.turno(f"bici:{ciudad}")
    if ciudad == "valencia":
        return valencia.valenbisi()             # Valenbisi da latitud y longitud
    if ciudad == "madrid":
        return con_posicion(madrid.bicimad(), madrid.URL_BICIMAD)
    return con_posicion(barcelona.bicing(), barcelona.URL_BICING)


def con_posicion(estaciones, url_gbfs):
    """Añade latitud y longitud a cada estación, buscándolas por  id."""
    posiciones = cache.obtener(f"posiciones:{url_gbfs}", CADUCIDAD_POSICIONES,
                               lambda: gbfs.posiciones(url_gbfs))
    resultado = []
    for e in estaciones:
        posicion = posiciones.get(str(e["id"]))
        if posicion is None:                    # estación sin posición conocida: no se puede pintar
            continue
        e["latitud"], e["longitud"] = posicion
        resultado.append(e)
    return resultado


def pedir_llegadas(ciudad, tipo, id_parada):
    """Pide las llegadas a la función que toca y las pasa por el filtrado."""
    incidencias = []
    if ciudad == "valencia" and tipo == "bus":
        cache.turno("emt-valencia")
        datos = valencia.emt(id_parada)
    elif ciudad == "valencia":
        cache.turno("fgv")
        datos, incidencias = valencia.metro([int(id_parada)])
    elif ciudad == "madrid" and tipo == "bus":
        token = cache.obtener("token:emt-madrid", CADUCIDAD_TOKEN, login_emt_madrid)
        cache.turno("emt-madrid")
        datos = madrid.emt(int(id_parada), token)
    elif ciudad == "madrid":
        cache.turno("crtm")
        datos = madrid.metro(id_parada)
    elif tipo == "bus":
        cache.turno("tmb")
        datos = barcelona.bus(int(id_parada), barcelona.leer_claves())
    else:
        cache.turno("tmb")
        datos = barcelona.metro(id_parada, barcelona.leer_claves())

    # Algunos trenes vienen sin destino (null).
    for d in datos:
        d["destino"] = d.get("destino") or "Sin destino"

    # El mismo filtrado que usa main.py: líneas, destinos y minutos con el mismo formato.
    tabla = filtrado.llegadas(datos, ciudad.capitalize(), tipo)
    tabla = tabla.sort_values("minutos")   # las más próximas primero
    return {
        "llegadas": tabla[["linea", "destino", "minutos"]].head(8).to_dict(orient="records"),
        "incidencias": list(dict.fromkeys(incidencias)),   # quita repetidas
    }


def login_emt_madrid():
    """Token de la EMT de Madrid. Si el login falla, error."""
    cache.turno("emt-madrid")
    token = madrid.emt_login()
    if not token:
        raise RuntimeError("El login de la EMT de Madrid ha fallado.")
    return token


def pedir_tiempo(ciudad):
    cache.turno("open-meteo")
    datos = tiempo.tiempo(ciudad.capitalize())
    if datos is None:
        raise RuntimeError("Open-Meteo no responde")
    return datos


def pedir_trenes():
    recorridos = cache.obtener("renfe:recorridos", CADUCIDAD_RECORRIDOS, renfe.leer_recorridos)
    cache.turno("renfe")
    return renfe.trenes(recorridos)