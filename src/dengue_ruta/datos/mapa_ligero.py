"""Contornos ligeros para el mapa con ficha: departamentos y municipios.

Parte de los contornos originales, donde dos municipios vecinos comparten exactamente los
mismos puntos de su límite. Cada tramo de límite se simplifica una sola vez, para los dos
lados, así que no quedan huecos ni traslapos. El contorno de un departamento es el borde
exterior de sus municipios (los distritos como Santa Marta o Cali hacen parte del suyo).
Los contornos se guardan ya proyectados como trazos SVG: la página los dibuja sin
librerías de mapas.

San Andrés y Providencia quedan lejos del continente: se dibujan ampliadas en un recuadro
abajo a la izquierda (sobre el Pacífico, donde no hay territorio colombiano), fuera de escala.

Uso: python -m dengue_ruta.datos.mapa_ligero  (requiere haber corrido datos.mapa)
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict

from dengue_ruta.config import Paths
from dengue_ruta.datos.mapa import polygons
from dengue_ruta.models.actual import DEPARTAMENTOS

#: lon mínima, lon máxima, lat mínima, lat máxima (Colombia continental)
LIMITES = (-79.2, -66.7, -4.35, 12.6)
ESCALA = 40  # píxeles por grado
TOLERANCIA = 0.006  # grados (unos 650 m)
CAPITAL = "Bogotá D.C."  # no es un departamento y no tiene población en riesgo
#: áreas del archivo de contornos que hoy hacen parte de un municipio. Mapiripana (Guainía)
#: se sumó a Barrancominas al crearse ese municipio (ordenanza 248 de 2019)
ANEXADAS = {"Mapiripana": "94343"}
ISLAS = "88"  # Archipiélago de San Andrés, Providencia y Santa Catalina
#: recuadro de las islas: lon mínima, lon máxima, lat mínima, lat máxima
RECUADRO = (-79.15, -76.0, -4.25, -0.75)
RECUADRO_TEXTO = "San Andrés y Providencia (fuera de escala)"
AUMENTO = 9  # cada isla se amplía alrededor de su centro para que se pueda tocar
#: dónde queda el centro de cada isla dentro del recuadro (lon, lat)
POSICION_ISLA = {"88564": (-77.55, -1.95), "88001": (-77.55, -3.3)}

Punto = tuple[float, float]


def in_frame(ring: list[Punto]) -> bool:
    lon0, lon1, lat0, lat1 = LIMITES
    lon = sum(p[0] for p in ring) / len(ring)
    lat = sum(p[1] for p in ring) / len(ring)
    return lon0 <= lon <= lon1 and lat0 <= lat <= lat1


def enlarge(rings: list[list[Punto]], cod: str) -> list[list[Punto]]:
    """La isla ampliada y movida a su lugar dentro del recuadro."""
    largest = max(rings, key=area)
    x = sum(p[0] for p in largest[:-1]) / (len(largest) - 1)
    y = sum(p[1] for p in largest[:-1]) / (len(largest) - 1)
    to_x, to_y = POSICION_ISLA[cod]
    return [
        [(round(to_x + AUMENTO * (a - x), 5), round(to_y + AUMENTO * (b - y), 5)) for a, b in ring]
        for ring in rings
    ]


def edges(ring: list[Punto]):
    """Lados de un anillo cerrado, sin importar el sentido."""
    return (frozenset((a, b)) for a, b in zip(ring, ring[1:], strict=False) if a != b)


def offset(point: Punto, a: Punto, b: Punto) -> float:
    """Distancia de un punto a la recta que une ``a`` y ``b``."""
    (px, py), (ax, ay), (bx, by) = point, a, b
    dx, dy = bx - ax, by - ay
    length = (dx * dx + dy * dy) ** 0.5
    if length == 0:
        return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
    return abs(dx * (py - ay) - dy * (px - ax)) / length


def douglas_peucker(line: list[Punto], tolerance: float) -> list[Punto]:
    """Puntos que se conservan de una línea abierta; los extremos siempre quedan."""
    keep = {0, len(line) - 1}
    stack = [(0, len(line) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        distances = [offset(point, line[a], line[b]) for point in line[a + 1 : b]]
        farthest = max(distances)
        if farthest > tolerance:
            middle = a + 1 + distances.index(farthest)
            keep.add(middle)
            stack += [(a, middle), (middle, b)]
    return [line[i] for i in sorted(keep)]


def kept_points(rings: list[list[Punto]], tolerance: float = TOLERANCIA) -> set[Punto]:
    """Puntos que sobreviven. Se decide por tramo de límite, igual para ambos vecinos."""
    around = defaultdict(set)
    for ring in rings:
        for a, b in zip(ring, ring[1:], strict=False):
            if a != b:
                around[a].add(b)
                around[b].add(a)
    junctions = {p for p, others in around.items() if len(others) != 2}

    kept = set(junctions)
    for ring in rings:
        open_ring = ring[:-1]
        cuts = [i for i, p in enumerate(open_ring) if p in junctions]
        # sin cruces (isla o enclave): se empieza en un punto fijo, el menor
        start = cuts[0] if cuts else open_ring.index(min(open_ring))
        loop = open_ring[start:] + open_ring[:start] + [open_ring[start]]
        arc = [loop[0]]
        for point in loop[1:]:
            arc.append(point)
            if point in junctions or len(arc) == len(loop):
                line = min(arc, arc[::-1])
                if line[0] == line[-1]:  # tramo cerrado: partirlo en el punto más lejano
                    x, y = line[0]
                    half = max(
                        range(len(line)),
                        key=lambda i: (line[i][0] - x) ** 2 + (line[i][1] - y) ** 2,
                    )
                    kept.update(douglas_peucker(line[: half + 1], tolerance))
                    kept.update(douglas_peucker(line[half:], tolerance))
                else:
                    kept.update(douglas_peucker(line, tolerance))
                arc = [point]
    # un anillo diminuto no puede quedar reducido a una línea
    for ring in rings:
        if len({p for p in ring if p in kept}) < 3:
            kept.update(ring)
    return kept


def thin(ring: list[Punto], kept: set[Punto]) -> list[Punto]:
    out = [p for p in ring[:-1] if p in kept]
    return [*out, out[0]]


def outline(rings: list[list[Punto]]) -> list[list[Punto]]:
    """Borde exterior de un grupo de anillos: los lados que no comparten entre sí."""
    count = Counter(edge for ring in rings for edge in edges(ring))
    around = defaultdict(list)
    for edge, times in count.items():
        if times == 1:
            a, b = sorted(edge)
            around[a].append(b)
            around[b].append(a)
    for others in around.values():
        others.sort()
    loops = []
    for start in sorted(around):
        while around[start]:
            loop = [start]
            while around[loop[-1]]:
                here = loop[-1]
                there = around[here].pop()
                around[there].remove(here)
                loop.append(there)
                if there == start:
                    break
            loops.append(loop)
    return loops


def label_point(ring: list[Punto]) -> Punto:
    """Un punto dentro del anillo: el centro del tramo horizontal más ancho a media altura."""
    ys = [p[1] for p in ring]
    y = (min(ys) + max(ys)) / 2 + 1e-7
    xs = sorted(
        x1 + (y - y1) * (x2 - x1) / (y2 - y1)
        for (x1, y1), (x2, y2) in zip(ring, ring[1:], strict=False)
        if (y1 > y) != (y2 > y)
    )
    left, right = max(zip(xs[::2], xs[1::2], strict=False), key=lambda s: s[1] - s[0])
    return (left + right) / 2, y


def area(ring: list[Punto]) -> float:
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:], strict=False))) / 2


def project(point: Punto) -> Punto:
    lon0, _, _, lat1 = LIMITES
    return round((point[0] - lon0) * ESCALA, 1), round((lat1 - point[1]) * ESCALA, 1)


def number(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0")


def svg_path(rings: list[list[Punto]]) -> str:
    out = []
    for ring in rings:
        points = [f"{number(x)},{number(y)}" for x, y in map(project, ring[:-1])]
        out.append("M" + "L".join(points) + "Z")
    return "".join(out)


def build(paths: Paths) -> dict:
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))["features"]

    originals = read(paths.raw / "mapa" / "municipios_geoboundaries.geojson")
    # mismo orden que los originales; trae el código DIVIPOLA de cada contorno
    coded = read(paths.gold / "brote" / "municipios.geojson")
    if len(originals) != len(coded):
        raise ValueError("Los contornos no coinciden: ejecute python -m dengue_ruta.datos.mapa")

    shapes = []  # (código o None, anillos)
    for original, known in zip(originals, coded, strict=True):
        rings = [
            [(round(p[0], 5), round(p[1], 5)) for p in ring]
            for polygon in polygons(original["geometry"])
            for ring in polygon
        ]
        cod = known["properties"]["cod"] or ANEXADAS.get(original["properties"]["shapeName"])
        if cod and cod[:2] == ISLAS:
            rings = enlarge(rings, cod)
        else:
            rings = [ring for ring in rings if in_frame(ring)]
        if rings:
            shapes.append((cod, rings))

    kept = kept_points([ring for _, rings in shapes for ring in rings])
    by_code, loose = defaultdict(list), []
    for cod, rings in shapes:
        thinned = [thin(ring, kept) for ring in rings]
        (by_code[cod] if cod else loose).extend(thinned)
    if loose:
        raise ValueError("Hay contornos sin código: agréguelos a ANEXADAS.")

    group_of = {cod: DEPARTAMENTOS.get(cod[:2]) or CAPITAL for cod in by_code}
    municipios, grupos = [], defaultdict(list)
    for cod, rings in by_code.items():
        group = group_of[cod]
        grupos[group] += rings
        shape = outline(rings)  # borra el límite interno de las áreas anexadas
        x, y = project(label_point(max(shape, key=area)))
        municipios.append({"cod": cod, "territorio": group, "d": svg_path(shape), "x": x, "y": y})

    territorios = []
    for name, rings in sorted(grupos.items()):
        loops = outline(rings)
        xs, ys = zip(*(project(p) for loop in loops for p in loop), strict=True)
        territorios.append(
            {"nombre": name, "d": svg_path(loops), "caja": [min(xs), min(ys), max(xs), max(ys)]}
        )

    rx0, ry0 = project((RECUADRO[0], RECUADRO[3]))
    rx1, ry1 = project((RECUADRO[1], RECUADRO[2]))
    for territory in territorios:
        a0, b0, a1, b1 = territory["caja"]
        inside = rx0 <= a0 and a1 <= rx1 and ry0 <= b0 and b1 <= ry1
        if territory["nombre"] == DEPARTAMENTOS[ISLAS]:
            if not inside:
                raise ValueError("Una isla se sale de su recuadro.")
        elif not (a1 < rx0 or a0 > rx1 or b1 < ry0 or b0 > ry1):
            raise ValueError("El recuadro de las islas tapa parte del continente.")
    recuadro = {"x": rx0, "y": ry0, "w": round(rx1 - rx0, 1), "h": round(ry1 - ry0, 1),
                "texto": RECUADRO_TEXTO}  # fmt: skip

    ancho, alto = project((LIMITES[1], LIMITES[2]))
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
        "departamentos": len(territorios),
        "municipios": len(municipios),
        "tamano_kb": round(target.stat().st_size / 1024),
    }


if __name__ == "__main__":
    print(build(Paths()))
