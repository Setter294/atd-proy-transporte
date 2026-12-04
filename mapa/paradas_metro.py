"""Estaciones de Metrovalencia, de la API de la app de FGV (la misma que usa valencia.metro()).
"""
import json
from pathlib import Path

import requests

URL_ESTACIONES = "https://www.fgv.es/fgv/app/es/api/v1/V/estaciones"
CABECERAS = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}
COPIA = Path(__file__).parent / "cache" / "metro_estaciones.json"


def descargar():
    """Pide la lista a FGV y devuelve los datos tal como vienen (lista de diccionarios)."""
    respuesta = requests.get(URL_ESTACIONES, headers=CABECERAS, timeout=15)
    respuesta.raise_for_status()        # si el código no es 200, lanza una excepción
    return respuesta.json()


def leer_estaciones():
    """Devuelve una lista de diccionarios {id, codigo, nombre, latitud, longitud, tipo}."""
    try:
        datos = descargar()
        COPIA.parent.mkdir(exist_ok=True)
        COPIA.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    except Exception as error:
        print("FGV no ha contestado, uso la copia en disco:", error)
        datos = json.loads(COPIA.read_text(encoding="utf-8"))  

    estaciones = []
    for e in datos:
        if e.get("deleted_at") or e.get("latitud") is None:     # dadas de baja o sin posición
            continue
        estaciones.append({
            "id": e["estacion_id_FGV"],
            "codigo": e["estacion_id_FGV"],
            "nombre": e["nombre"],
            "latitud": e["latitud"],
            "longitud": e["longitud"],
            "tipo": "metro",
        })
    return estaciones


if __name__ == "__main__":
    estaciones = leer_estaciones()
    print(f"Metrovalencia: {len(estaciones)} estaciones. La primera: {estaciones[0]}")