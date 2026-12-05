"""Contornos ligeros para el mapa con ficha: departamentos o distritos y municipios.

Une los municipios de cada territorio del boletín (departamento o distrito), simplifica
los contornos y los guarda ya proyectados como trazos SVG, para que la página los dibuje
sin librerías de mapas.

Requiere shapely solo al generar el archivo (la app no lo usa):
    pip install shapely
    python -m dengue_ruta.datos.mapa_ligero
"""

from __future__ import annotations

import json

from dengue_ruta.config import Paths
from dengue_ruta.models.actual import territory

#: lon mínima, lon máxima, lat mínima, lat máxima (Colombia continental)
LIMITES = (-79.2, -66.7, -4.35, 12.6)
ESCALA = 40  # píxeles por grado
TOLERANCIA_TERRITORIO = 0.03  # grados
TOLERANCIA_MUNICIPIO = 0.012
SIN_TERRITORIO = "Bogotá D.C."  # sin población en riesgo: no está en el boletín


def projector():
    lon0, _, _, lat1 = LIMITES

    def point(lon: float, lat: float) -> tuple[int, int]:
        return round((lon - lon0) * ESCALA), round((lat1 - lat) * ESCALA)

    return point


def svg_path(geometry, point) -> str:
    polygons = [geometry] if geometry.geom_type == "Polygon" else list(geometry.geoms)
    polygons = [p for p in polygons if p.geom_type == "Polygon"]
    out = []
    for polygon in polygons:
        if len(polygons) > 1 and polygon.area < 0.0004:  # islotes que no se ven
            continue
        for ring in [polygon.exterior, *polygon.interiors]:  # los huecos son distritos
            points = []
            for lon, lat in ring.coords:
                xy = point(lon, lat)
                if not points or xy != points[-1]:
                    points.append(xy)
            if len(points) > 2:
                out.append("M" + "L".join(f"{x},{y}" for x, y in points) + "Z")
    return "".join(out)


def build(paths: Paths) -> dict:
    from shapely import simplify
    from shapely.geometry import box, shape
    from shapely.ops import unary_union

    point = projector()
    lon0, lon1, lat0, lat1 = LIMITES
    frame = box(lon0, lat0, lon1, lat1)
    features = json.loads(
        (paths.gold / "brote" / "municipios.geojson").read_text(encoding="utf-8")
    )["features"]

    municipios, grupos = [], {}
    for feature in features:
        cod = feature["properties"]["cod"]
        if not cod:
            continue
        geometry = shape(feature["geometry"]).buffer(0).intersection(frame)
        if geometry.is_empty:
            continue
        nombre = territory(cod) or SIN_TERRITORIO
        grupos.setdefault(nombre, []).append(geometry)
        trazo = svg_path(simplify(geometry, TOLERANCIA_MUNICIPIO), point)
        if trazo:
            centro = geometry.representative_point()  # dónde va el nombre
            x, y = point(centro.x, centro.y)
            municipios.append({"cod": cod, "territorio": nombre, "d": trazo, "x": x, "y": y})

    territorios = []
    for nombre, partes in sorted(grupos.items()):
        geometry = simplify(unary_union([p.buffer(0.002) for p in partes]), TOLERANCIA_TERRITORIO)
        x0, y1 = point(geometry.bounds[0], geometry.bounds[1])
        x1, y0 = point(geometry.bounds[2], geometry.bounds[3])
        territorios.append(
            {"nombre": nombre, "d": svg_path(geometry, point), "caja": [x0, y0, x1, y1]}
        )

    ancho, alto = point(lon1, lat0)
    target = paths.gold / "mapa" / "mapa_ligero.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {"ancho": ancho, "alto": alto, "territorios": territorios, "municipios": municipios},
            ensure_ascii=False,
            separators=(",", ":"),
        ),
        encoding="utf-8",
    )
    return {
        "territorios": len(territorios),
        "municipios": len(municipios),
        "tamano_kb": round(target.stat().st_size / 1024),
    }


if __name__ == "__main__":
    print(build(Paths()))
