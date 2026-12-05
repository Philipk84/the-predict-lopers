"""Cruza los contornos municipales con los códigos DIVIPOLA y los aligera para el mapa.

El archivo de contornos no trae códigos. Se cruza por nombre y ubicación: la cabecera
municipal (coordenadas DIVIPOLA) debe caer dentro del contorno o cerca de él.

Uso: python -m dengue_ruta.datos.mapa
"""

from __future__ import annotations

import json
import re
import unicodedata

import numpy as np
import pandas as pd

from dengue_ruta.config import Paths

TOLERANCIA = 0.004  # grados (unos 450 m) al simplificar el contorno
CERCA = 0.5  # grados: distancia máxima para aceptar un nombre igual


def normalize(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", plain.lower())


def polygons(geometry: dict) -> list[list]:
    """Lista de polígonos; cada uno es una lista de anillos."""
    coordinates = geometry["coordinates"]
    return [coordinates] if geometry["type"] == "Polygon" else coordinates


def contains(shape: list[list], lon: float, lat: float) -> bool:
    """Punto en polígono (regla par-impar sobre todos los anillos)."""
    inside = False
    for polygon in shape:
        for ring in polygon:
            xy = np.asarray(ring, dtype=float)
            x1, y1 = xy[:-1, 0], xy[:-1, 1]
            x2, y2 = xy[1:, 0], xy[1:, 1]
            crosses = (y1 > lat) != (y2 > lat)
            at = x1[crosses] + (lat - y1[crosses]) * (x2[crosses] - x1[crosses]) / (
                y2[crosses] - y1[crosses]
            )
            inside ^= bool((at > lon).sum() % 2)
    return inside


def distance(shape: list[list], lon: float, lat: float) -> float:
    """0 si el punto está dentro; si no, distancia al vértice más cercano."""
    if contains(shape, lon, lat):
        return 0.0
    xy = np.vstack([np.asarray(ring, dtype=float) for polygon in shape for ring in polygon])
    return float(np.hypot(xy[:, 0] - lon, xy[:, 1] - lat).min())


def match(features: list[dict], places: pd.DataFrame) -> tuple[dict[int, str], dict]:
    """Devuelve {índice del contorno: código} y cuántos se cruzaron de cada forma."""
    shapes = [polygons(f["geometry"]) for f in features]
    names = [normalize(f["properties"]["shapeName"]) for f in features]
    assigned: dict[int, str] = {}
    pending = {}
    counts = {"por_nombre_y_ubicacion": 0, "solo_por_ubicacion": 0}

    candidates = []  # (distancia, índice, código) con el mismo nombre
    for place in places.itertuples():
        pending[place.cod] = place
        for i, name in enumerate(names):
            if name == normalize(place.nombre):
                d = distance(shapes[i], place.lon, place.lat)
                if d <= CERCA:
                    candidates.append((d, i, place.cod))
    for _, i, cod in sorted(candidates):
        if i not in assigned and cod in pending:
            assigned[i] = cod
            del pending[cod]
            counts["por_nombre_y_ubicacion"] += 1

    for cod, place in list(pending.items()):
        for i, shape in enumerate(shapes):
            if i not in assigned and contains(shape, place.lon, place.lat):
                assigned[i] = cod
                del pending[cod]
                counts["solo_por_ubicacion"] += 1
                break

    counts["municipios_sin_contorno"] = len(pending)
    counts["contornos_sin_codigo"] = len(features) - len(assigned)
    return assigned, counts


def simplify(ring: list, tolerance: float = TOLERANCIA) -> list:
    """Douglas-Peucker; conserva el anillo original si quedaría degenerado."""
    xy = np.asarray(ring, dtype=float)
    keep = np.zeros(len(xy), dtype=bool)
    keep[[0, -1]] = True
    stack = [(0, len(xy) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        segment = xy[b] - xy[a]
        offset = xy[a + 1 : b] - xy[a]
        length = np.hypot(*segment)
        if length == 0:
            d = np.hypot(offset[:, 0], offset[:, 1])
        else:
            d = np.abs(segment[0] * offset[:, 1] - segment[1] * offset[:, 0]) / length
        i = int(d.argmax())
        if d[i] > tolerance:
            middle = a + 1 + i
            keep[middle] = True
            stack += [(a, middle), (middle, b)]
    result = xy[keep] if keep.sum() >= 4 else xy
    return np.round(result, 4).tolist()


def build(paths: Paths) -> dict:
    source = paths.raw / "mapa" / "municipios_geoboundaries.geojson"
    features = json.loads(source.read_text(encoding="utf-8"))["features"]
    divipola = pd.read_csv(paths.raw / "municipios" / "divipola.csv", dtype=str)
    places = pd.DataFrame(
        {
            "cod": divipola["cod_mpio"],
            "nombre": divipola["nom_mpio"],
            "departamento": divipola["dpto"],
            "lat": divipola["latitud"].str.replace(",", ".").astype(float),
            "lon": divipola["longitud"].str.replace(",", ".").astype(float),
        }
    )
    assigned, counts = match(features, places)
    info = places.set_index("cod")

    output = []
    for i, feature in enumerate(features):
        cod = assigned.get(i)
        shape = [[simplify(ring) for ring in p] for p in polygons(feature["geometry"])]
        output.append(
            {
                "type": "Feature",
                "properties": {
                    "cod": cod,
                    "nombre": info.at[cod, "nombre"] if cod else feature["properties"]["shapeName"],
                    "departamento": info.at[cod, "departamento"] if cod else "",
                },
                "geometry": {"type": "MultiPolygon", "coordinates": shape},
            }
        )
    target = paths.gold / "brote" / "municipios.geojson"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": output},
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    return counts | {"tamano_mb": round(target.stat().st_size / 1e6, 2)}


if __name__ == "__main__":
    print(build(Paths()))
