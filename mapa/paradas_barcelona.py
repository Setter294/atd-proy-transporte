"""Todas las paradas de bus y estaciones de metro de Barcelona, de la API de TMB (transit).

Usa las mismas claves que Barcelona/barcelona.py (TMB_APP_ID y TMB_APP_KEY del .env).
Los ids que devuelve son justo los que necesitan barcelona.bus(parada) y barcelona.metro(codigos).
"""
import requests

from Barcelona import barcelona
from mapa.copia import con_copia


def pedir_tmb(ruta):
    """GET a la API de TMB con las claves; devuelve la lista de "features" (formato GeoJSON)."""
    claves = barcelona.leer_claves()
    parametros = {"app_id": claves["TMB_APP_ID"], "app_key": claves["TMB_APP_KEY"]}
    respuesta = requests.get(barcelona.URL_TMB + ruta, params=parametros, timeout=60)
    respuesta.raise_for_status()
    return respuesta.json()["features"]


def bus():
    """Paradas de bus: {id, codigo, nombre, latitud, longitud, tipo}. id = CODI_PARADA."""
    paradas = {}
    for f in pedir_tmb("transit/parades"):
        p = f["properties"]
        longitud, latitud = f["geometry"]["coordinates"]        # GeoJSON: primero la longitud
        paradas.setdefault(p["CODI_PARADA"], {                  # si ya estaba, se queda la primera
            "id": p["CODI_PARADA"], "codigo": p["CODI_PARADA"], "nombre": p["NOM_PARADA"],
            "latitud": latitud, "longitud": longitud, "tipo": "bus",
        })
    return list(paradas.values())


def metro():
    """Estaciones de metro, una por estación (no por línea): id = sus códigos unidos, p. ej. "126,326".

    TMB da una fila por estación Y línea (Catalunya sale en la L1 y en la L3). Se agrupan por
    CODI_GRUP_ESTACIO, que es el mismo para todas las líneas de una misma estación.
    """
    grupos = {}
    for f in pedir_tmb("transit/linies/metro/estacions"):
        p = f["properties"]
        longitud, latitud = f["geometry"]["coordinates"]
        grupo = grupos.setdefault(p["CODI_GRUP_ESTACIO"], {
            "nombre": p["NOM_ESTACIO"], "codigos": [], "lineas": [], "latitudes": [], "longitudes": [],
        })
        grupo["codigos"].append(str(p["CODI_ESTACIO"]))
        grupo["lineas"].append(p["NOM_LINIA"])
        grupo["latitudes"].append(latitud)
        grupo["longitudes"].append(longitud)

    estaciones = []
    for g in grupos.values():
        codigos = ",".join(sorted(set(g["codigos"])))           # "126,326", como en barcelona.py
        estaciones.append({
            "id": codigos, "codigo": " · ".join(sorted(set(g["lineas"]))),   # "L1 · L3"
            "nombre": g["nombre"],
            "latitud": sum(g["latitudes"]) / len(g["latitudes"]),           # punto medio
            "longitud": sum(g["longitudes"]) / len(g["longitudes"]),
            "tipo": "metro",
        })
    return estaciones


def leer_bus():
    return con_copia("barcelona_bus", bus)


def leer_metro():
    return con_copia("barcelona_metro", metro)
