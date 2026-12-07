"""Exploración (temporal, NO se sube a git): cómo vienen los datos de Renfe.

Ejecutar desde la RAÍZ del repo:   python mapa/explorar_renfe.py
"""
import io
import json
import zipfile

import requests

CABECERAS = {"User-Agent": "Mozilla/5.0"}
URL_GTFS = "https://ssl.renfe.com/gtransit/Fichero_AV_LD/google_transit.zip"
URL_POSICIONES = "https://gtfsrt.renfe.com/vehicle_positions_LD.json"
URL_RETRASOS = "https://gtfsrt.renfe.com/trip_updates_LD.json"


def titulo(texto):
    print("\n" + "=" * 70 + "\n" + texto + "\n" + "=" * 70)


def corto(objeto, limite=600):
    texto = json.dumps(objeto, ensure_ascii=False)
    return texto if len(texto) <= limite else texto[:limite] + " ...[recortado]"


# ------------------------------------------------------------ 1. GTFS de horarios (AV y LD)
titulo("1. GTFS de horarios de Renfe (AV/LD)")
r = requests.get(URL_GTFS, headers=CABECERAS, timeout=120)
print("Código:", r.status_code, "| tamaño:", len(r.content), "bytes")
z = zipfile.ZipFile(io.BytesIO(r.content))
print("Ficheros:", z.namelist())


def lineas(nombre):
    return z.read(nombre).decode("utf-8-sig").splitlines()


for fichero in ["trips.txt", "stop_times.txt", "routes.txt", "calendar.txt", "calendar_dates.txt"]:
    if fichero in z.namelist():
        filas = lineas(fichero)
        print(f"\n{fichero}: {len(filas) - 1} filas")
        for fila in filas[:3]:
            print("   ", fila)

stops = lineas("stops.txt")
print(f"\nstops.txt: {len(stops) - 1} filas  ->  {stops[0]}")
print("Estaciones de las tres ciudades:")
for fila in stops:
    if any(nombre in fila for nombre in ["Atocha", "Chamart", "Sants", "Sorolla", "Valencia", "València"]):
        print("   ", fila)

trip_ids = {fila.split(",")[0] for fila in lineas("trips.txt")[1:]}
cabecera_trips = lineas("trips.txt")[0].split(",")
if cabecera_trips[0] != "trip_id":
    columna = cabecera_trips.index("trip_id")
    trip_ids = {fila.split(",")[columna] for fila in lineas("trips.txt")[1:]}

# ------------------------------------------------------------ 2 y 3. Tiempo real
for nombre, url in [("2. Posiciones (vehicle_positions_LD.json)", URL_POSICIONES),
                    ("3. Retrasos (trip_updates_LD.json)", URL_RETRASOS)]:
    titulo(nombre)
    datos = requests.get(url, headers=CABECERAS, timeout=30).json()
    entidades = datos.get("entity", [])
    print("Claves:", list(datos.keys()), "| entidades:", len(entidades))
    for e in entidades[:2]:
        print("Ejemplo:", corto(e))
    # ¿Coinciden los tripId del tiempo real con los trip_id del GTFS?
    ids_rt = [(e.get("vehicle") or e.get("tripUpdate") or {}).get("trip", {}).get("tripId") for e in entidades]
    ids_rt = [i for i in ids_rt if i]
    coinciden = [i for i in ids_rt if i in trip_ids]
    print(f"tripId que existen tal cual en trips.txt: {len(coinciden)} de {len(ids_rt)}")
    if ids_rt and not coinciden:
        print("Ejemplo de tripId en tiempo real:", ids_rt[:3])
        print("Ejemplo de trip_id en trips.txt:", sorted(trip_ids)[:3])
