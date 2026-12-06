"""Todas las paradas de bus (EMT) y estaciones de metro de Madrid
"""
import io
import re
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
    "bus": ("madrid_emt_bus.zip", "https://servicios.emtmadrid.es:8443/gtfs/transitemt.zip"),
}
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
        zipfile.ZipFile(io.BytesIO(respuesta.content))
        CARPETA_GTFS.mkdir(exist_ok=True)
        fichero.write_bytes(respuesta.content)
    except Exception as error:
        if not fichero.exists():
            raise
        print(f"GTFS de Madrid {tipo}: no se ha podido actualizar, uso el que hay:", error)
    return fichero


def numero_final(texto):
    encontrado = re.search(r"(\d+)$", str(texto))
    return int(encontrado.group(1)) if encontrado else None


def paradas(tipo):
    """Lista de diccionarios {id, codigo, nombre, latitud, longitud, tipo}."""
    with zipfile.ZipFile(zip_gtfs(tipo)) as z:
        with z.open("stops.txt") as f:
            df = pd.read_csv(f, dtype=str)

    if tipo == "metro":
        df = df[df["stop_id"].str.startswith("par_4_")].copy()
        df["id"] = df["stop_id"].str[len("par_"):]
    else:
        if "location_type" in df.columns:
            df = df[df["location_type"].fillna("0").isin(["0", ""])].copy()
        codigos = df["stop_code"].fillna(df["stop_id"]) if "stop_code" in df.columns else df["stop_id"]
        df["id"] = codigos.map(numero_final)
        df = df.dropna(subset=["id"])
        df["id"] = df["id"].astype(int)
        df["stop_code"] = df["id"].astype(str)
    df["nombre"] = df["stop_name"].map(filtrado.limpiar_nombre)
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
