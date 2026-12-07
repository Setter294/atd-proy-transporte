"""Trenes de Renfe (AVE y Larga Distancia) entre Valencia, Madrid y Barcelona, en tiempo real."""
import io
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

URL_GTFS = "https://ssl.renfe.com/gtransit/Fichero_AV_LD/google_transit.zip"
URL_POSICIONES = "https://gtfsrt.renfe.com/vehicle_positions_LD.json"
URL_RETRASOS = "https://gtfsrt.renfe.com/trip_updates_LD.json"

FICHERO_GTFS = Path(__file__).parent / "gtfs" / "renfe.zip"
CADUCIDAD_ZIP = 24 * 3600               # los horarios cambian cada día

PREFIJOS = {"Madrid-": "madrid", "Barcelona-": "barcelona", "València-": "valencia"}


def zip_gtfs():
    """Devuelve la ruta del zip de horarios; lo descarga si no existe o tiene más de un día."""
    if FICHERO_GTFS.exists() and time.time() - FICHERO_GTFS.stat().st_mtime < CADUCIDAD_ZIP:
        return FICHERO_GTFS
    try:
        respuesta = requests.get(URL_GTFS, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
        respuesta.raise_for_status()
        zipfile.ZipFile(io.BytesIO(respuesta.content))      # comprobar que es un zip de verdad
        FICHERO_GTFS.parent.mkdir(exist_ok=True)
        FICHERO_GTFS.write_bytes(respuesta.content)
    except Exception as error:
        if not FICHERO_GTFS.exists():
            raise
        print("GTFS de Renfe: no se ha podido actualizar, uso el que hay:", error)
    return FICHERO_GTFS


def ciudad_de(nombre):
    """'madrid', 'barcelona', 'valencia' o None."""
    for prefijo, ciudad in PREFIJOS.items():
        if nombre.startswith(prefijo):
            return ciudad
    return None


def hora(texto):
    horas, minutos = texto.split(":")[:2]
    return f"{int(horas) % 24:02d}:{minutos}"


def leer_recorridos():
    with zipfile.ZipFile(zip_gtfs()) as z:
        estaciones = pd.read_csv(z.open("stops.txt"), dtype=str)
        horarios = pd.read_csv(z.open("stop_times.txt"), dtype=str)
        viajes = pd.read_csv(z.open("trips.txt"), dtype=str)
        rutas = pd.read_csv(z.open("routes.txt"), dtype=str)

    estaciones["stop_name"] = estaciones["stop_name"].str.strip()
    estaciones["ciudad"] = estaciones["stop_name"].map(ciudad_de)
    horarios = horarios.merge(estaciones[["stop_id", "stop_name", "stop_lat", "stop_lon", "ciudad"]],
                              on="stop_id")

    # Un tren es del corredor si para en al menos dos de las tres ciudades.
    ciudades_por_viaje = horarios.dropna(subset=["ciudad"]).groupby("trip_id")["ciudad"].nunique()
    corredor = ciudades_por_viaje[ciudades_por_viaje >= 2].index
    horarios = horarios[horarios["trip_id"].isin(corredor)].copy()
    horarios["orden"] = horarios["stop_sequence"].astype(int)
    horarios = horarios.sort_values(["trip_id", "orden"])

    # Nombre del tren: tipo (AVE, Avlo, Euromed...) + número
    tipos = dict(zip(rutas["route_id"], rutas["route_short_name"].fillna("Tren")))
    nombres = {}
    for v in viajes.itertuples():
        numero = str(v.trip_short_name).lstrip("0") if pd.notna(v.trip_short_name) else ""
        nombres[v.trip_id] = f"{tipos.get(v.route_id, 'Tren')} {numero}".strip()

    recorridos = {}
    for trip_id, filas in horarios.groupby("trip_id"):
        recorridos[trip_id] = {
            "tren": nombres.get(trip_id, "Tren"),
            "paradas": [{"id": f.stop_id, "nombre": f.stop_name,
                         "latitud": float(f.stop_lat), "longitud": float(f.stop_lon),
                         "llegada": hora(f.arrival_time), "salida": hora(f.departure_time)}
                        for f in filas.itertuples()],
        }
    return recorridos


def pedir_json(url):
    respuesta = requests.get(url, timeout=20)
    respuesta.raise_for_status()
    return respuesta.json()


def trenes(recorridos):
    """Trenes del corredor que están circulando ahora, con posición, retraso y paradas."""
    posiciones = pedir_json(URL_POSICIONES)["entity"]

    retrasos = {}
    for entidad in pedir_json(URL_RETRASOS)["entity"]:
        viaje = entidad["tripUpdate"]
        if "delay" in viaje:
            retrasos[viaje["trip"]["tripId"]] = viaje["delay"]

    resultado = []
    for entidad in posiciones:
        v = entidad["vehicle"]
        trip_id = v["trip"]["tripId"]
        if trip_id not in recorridos:
            continue
        recorrido = recorridos[trip_id]
        paradas = recorrido["paradas"]
        nombre_parada = {p["id"]: p["nombre"] for p in paradas}
        retraso = retrasos.get(trip_id)
        resultado.append({
            "id": trip_id,
            "tren": recorrido["tren"],
            "latitud": v["position"]["latitude"],
            "longitud": v["position"]["longitude"],
            "origen": paradas[0]["nombre"],
            "destino": paradas[-1]["nombre"],
            # STOPPED_AT: está parado en esa estación; si no, es la siguiente a la que llega
            "parado": v.get("currentStatus") == "STOPPED_AT",
            "estacion": nombre_parada.get(v.get("stopId"), ""),
            "retraso": None if retraso is None else round(retraso / 60),     # minutos
            "paradas": paradas,
        })
    return resultado