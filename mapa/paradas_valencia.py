"""Paradas de bus de la EMT de Valencia, leídas del GTFS.
"""
import zipfile
from pathlib import Path

import pandas as pd

CARPETA_GTFS = Path(__file__).parent / "gtfs"
GTFS = {
    "bus": CARPETA_GTFS / "emt_valencia.zip",
}


def leer_paradas(tipo):
    """Devuelve una lista de diccionarios {id, codigo, nombre, latitud, longitud, tipo}."""
    with zipfile.ZipFile(GTFS[tipo]) as z:
        with z.open("stops.txt") as f:
            # dtype=str en los códigos: "0012" no debe convertirse en el número 12.
            df = pd.read_csv(f, dtype={"stop_id": str, "stop_code": str})

    # location_type: 0 = andén/parada, 1 = estación, 2 = boca de entrada...
    # El metro tiene varios andenes por estación: si hay estaciones (1), nos quedamos con ellas.
    if "location_type" in df.columns:
        tipos = df["location_type"].fillna(0)
        if (tipos == 1).any():
            df = df[tipos == 1]
        else:
            df = df[tipos == 0]

    df = pd.DataFrame({
        "id": df["stop_id"],
        "codigo": df["stop_code"] if "stop_code" in df.columns else df["stop_id"],
        "nombre": df["stop_name"],
        "latitud": df["stop_lat"],
        "longitud": df["stop_lon"],
        "tipo": tipo,
    })
    df["codigo"] = df["codigo"].fillna(df["id"])    
    df = df.dropna(subset=["latitud", "longitud"])  
    return df.to_dict(orient="records")


if __name__ == "__main__":
    for tipo in GTFS:
        paradas = leer_paradas(tipo)
        print(f"{tipo}: {len(paradas)} paradas. La primera: {paradas[0]}")