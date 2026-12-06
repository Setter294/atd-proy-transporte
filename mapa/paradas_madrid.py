"""Todas las paradas de bus (EMT) y estaciones de metro de Madrid, de los GTFS del CRTM.

En los GTFS del CRTM cada parada tiene un stop_id del tipo "par_<modo>_<código>":
  - metro (modo 4):  "par_4_12"  -> "4_12", justo el código que usa madrid.metro("4_12")
  - EMT   (modo 6):  "par_6_72"  -> stop_code 72, el número que usa madrid.emt(72, token)
Las filas "acc_..." (accesos) y "est_..." (estaciones que agrupan varios modos) se descartan.

Los zip se descargan a mapa/gtfs/ y se reutilizan 7 días; si la descarga falla se usa el que haya.
"""
import io
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

import filtrado
from mapa.copia import con_copia

CARPETA_GTFS = Path(__file__).parent / "gtfs"
GTFS = {
    "metro": ("madrid_metro.zip",
              "https://crtm.maps.arcgis.com/sharing/rest/content/items/5c7f2951962540d69ffe8f640d94c246/data"),
    "bus": ("madrid_emt.zip",
            "https://www.arcgis.com/sharing/rest/content/items/357e63c2904f43aeb5d8a267a64346d8/data"),
}
MODO = {"metro": "4", "bus": "6"}
CADUCIDAD_ZIP = 7 * 24 * 3600           # segundos


def zip_gtfs(tipo):
    """Devuelve la ruta del zip; lo descarga si no existe o tiene más de 7 días."""
    nombre, url = GTFS[tipo]
    fichero = CARPETA_GTFS / nombre
    if fichero.exists() and time.time() - fichero.stat().st_mtime < CADUCIDAD_ZIP:
        return fichero
    try:
        respuesta = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
        respuesta.raise_for_status()
        zipfile.ZipFile(io.BytesIO(respuesta.content))          # comprueba que es un zip de verdad
        CARPETA_GTFS.mkdir(exist_ok=True)
        fichero.write_bytes(respuesta.content)
    except Exception as error:
        if not fichero.exists():
            raise
        print(f"GTFS de Madrid {tipo}: no se ha podido actualizar, uso el que hay:", error)
    return fichero


def paradas(tipo):
    """Lista de diccionarios {id, codigo, nombre, latitud, longitud, tipo}."""
    with zipfile.ZipFile(zip_gtfs(tipo)) as z:
        with z.open("stops.txt") as f:
            df = pd.read_csv(f, dtype=str)

    prefijo = f"par_{MODO[tipo]}_"
    df = df[df["stop_id"].str.startswith(prefijo)].copy()
    if tipo == "metro":
        df["id"] = df["stop_id"].str[len("par_"):]              # "par_4_12" -> "4_12"
    else:
        df["id"] = df["stop_code"].astype(int)                  # 72, como en PARADAS_EMT
    df["nombre"] = df["stop_name"].map(filtrado.limpiar_nombre) # "PLAZA DE CASTILLA" -> "Plaza de Castilla"
    df["latitud"] = df["stop_lat"].astype(float)
    df["longitud"] = df["stop_lon"].astype(float)
    df["codigo"] = df["stop_code"]
    df["tipo"] = tipo
    df = df.drop_duplicates(subset="id")
    return df[["id", "codigo", "nombre", "latitud", "longitud", "tipo"]].to_dict(orient="records")


def leer_bus():
    return con_copia("madrid_bus", lambda: paradas("bus"))


def leer_metro():
    return con_copia("madrid_metro", lambda: paradas("metro"))
