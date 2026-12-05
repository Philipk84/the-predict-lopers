"""Contornos ligeros para el mapa con ficha: departamentos y municipios.

Une los municipios de cada departamento (los distritos de Cali, Buenaventura, Santa Marta,
Barranquilla y Cartagena quedan dentro del suyo), simplifica
los contornos y los guarda ya proyectados como trazos SVG, para que la página los dibuje
sin librerías de mapas.

San Andrés y Providencia quedan lejos del continente: se dibujan ampliadas en un recuadro
abajo a la izquierda (sobre el Pacífico, donde no hay territorio colombiano), fuera de escala.

Requiere shapely solo al generar el archivo (la app no lo usa):
    pip install -e .[mapa]
    python -m dengue_ruta.datos.mapa_ligero
"""

from __future__ import annotations

import json

from dengue_ruta.config import Paths
from dengue_ruta.models.actual import DEPARTAMENTOS

#: lon mínima, lon máxima, lat mínima, lat máxima (Colombia continental)
LIMITES = (-79.2, -66.7, -4.35, 12.6)
ESCALA = 40  # píxeles por grado
TOLERANCIA_TERRITORIO = 0.03  # grados
TOLERANCIA_MUNICIPIO = 0.012
HUECO_MINIMO = 0.02  # grados²: más pequeños son rendijas entre municipios, no enclaves
SIN_TERRITORIO = "Bogotá D.C."  # sin población en riesgo: no está en el boletín
ISLAS = "88"  # Archipiélago de San Andrés, Providencia y Santa Catalina
#: recuadro de las islas: lon mínima, lon máxima, lat mínima, lat máxima
RECUADRO = (-79.15, -76.0, -4.25, -0.75)
RECUADRO_TEXTO = "San Andrés y Providencia (fuera de escala)"
AUMENTO = 9  # cada isla se amplía alrededor de su centro para que se pueda tocar
#: dónde queda el centro de cada isla dentro del recuadro (lon, lat)
POSICION_ISLA = {"88564": (-77.55, -1.95), "88001": (-77.55, -3.3)}


def projector():
    lon0, _, _, lat1 = LIMITES

    def point(lon: float, lat: float) -> tuple[int, int]:
        return round((lon - lon0) * ESCALA), round((lat1 - lat) * ESCALA)

    return point


def svg_path(geometry, point) -> str:
    from shapely.geometry import Polygon

    polygons = [geometry] if geometry.geom_type == "Polygon" else list(geometry.geoms)
    polygons = [p for p in polygons if p.geom_type == "Polygon"]
    out = []
    for polygon in polygons:
        if len(polygons) > 1 and polygon.area < 0.0004:  # islotes que no se ven
            continue
        huecos = [h for h in polygon.interiors if Polygon(h).area >= HUECO_MINIMO]
        for ring in [polygon.exterior, *huecos]:  # solo enclaves reales (p. ej. Bogotá)
            points = []
            for lon, lat in ring.coords:
                xy = point(lon, lat)
                if not points or xy != points[-1]:
                    points.append(xy)
            if len(points) > 2:
                out.append("M" + "L".join(f"{x},{y}" for x, y in points) + "Z")
    return "".join(out)


def isla(geometry, cod: str):
    """La isla ampliada y movida a su lugar dentro del recuadro."""
    from shapely.affinity import scale, translate

    grande = scale(geometry, AUMENTO, AUMENTO, origin="centroid")
    centro = grande.centroid
    lon, lat = POSICION_ISLA[cod]
    return translate(grande, lon - centro.x, lat - centro.y)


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
        extra = {}
        if not cod:
            if feature["properties"].get("nombre") != "Mapiripana":
                continue
            # corregimiento de Guainía sin código en la fuente: sin él quedaba un hueco en el mapa
            cod, extra = "94663", {"nombre": "Mapiripana"}
        geometry = shape(feature["geometry"]).buffer(0)
        if cod[:2] == ISLAS:
            geometry = isla(geometry, cod)
        else:
            geometry = geometry.intersection(frame)
        if geometry.is_empty:
            continue
        nombre = DEPARTAMENTOS.get(cod[:2]) or SIN_TERRITORIO
        grupos.setdefault(nombre, []).append(geometry)
        trazo = svg_path(simplify(geometry, TOLERANCIA_MUNICIPIO), point)
        if trazo:
            centro = geometry.representative_point()  # dónde va el nombre
            x, y = point(centro.x, centro.y)
            municipios.append(
                {"cod": cod, "territorio": nombre, "d": trazo, "x": x, "y": y, **extra}
            )

    territorios = []
    for nombre, partes in sorted(grupos.items()):
        geometry = simplify(unary_union([p.buffer(0.002) for p in partes]), TOLERANCIA_TERRITORIO)
        x0, y1 = point(geometry.bounds[0], geometry.bounds[1])
        x1, y0 = point(geometry.bounds[2], geometry.bounds[3])
        territorios.append(
            {"nombre": nombre, "d": svg_path(geometry, point), "caja": [x0, y0, x1, y1]}
        )

    continente = unary_union([g for n, gs in grupos.items() if n != DEPARTAMENTOS[ISLAS] for g in gs])
    caja = box(RECUADRO[0], RECUADRO[2], RECUADRO[1], RECUADRO[3])
    if caja.intersects(continente):
        raise ValueError("El recuadro de las islas tapa parte del continente.")
    if not all(caja.contains(g) for g in grupos.get(DEPARTAMENTOS[ISLAS], [])):
        raise ValueError("Una isla se sale de su recuadro.")
    rx0, ry0 = point(RECUADRO[0], RECUADRO[3])
    rx1, ry1 = point(RECUADRO[1], RECUADRO[2])
    recuadro = {"x": rx0, "y": ry0, "w": rx1 - rx0, "h": ry1 - ry0, "texto": RECUADRO_TEXTO}

    ancho, alto = point(lon1, lat0)
    target = paths.gold / "mapa" / "mapa_ligero.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {"ancho": ancho, "alto": alto, "territorios": territorios, "municipios": municipios,
             "recuadro": recuadro},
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
