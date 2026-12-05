import json
import re
from collections import Counter
from pathlib import Path

from dengue_ruta.datos.mapa_ligero import edges, kept_points, outline, thin
from dengue_ruta.models.actual import DEPARTAMENTOS, DISTRITOS, departamento

ROOT = Path(__file__).resolve().parents[1]


def sides(path: str):
    for part in re.findall(r"M([^Z]+)Z", path):
        points = [tuple(map(float, p.split(","))) for p in part.split("L")]
        yield from edges([*points, points[0]])


def test_districts_belong_to_their_department():
    assert departamento("47001") == "Magdalena"
    assert {departamento(code) for code in DISTRITOS} <= set(DEPARTAMENTOS.values())


def test_neighbours_keep_the_same_border_after_simplifying():
    border = [(1.0, 0.0), (1.001, 0.5), (1.0, 1.0)]  # el punto del medio casi no se nota
    left = [(0.0, 0.0), *border, (0.0, 1.0), (0.0, 0.0)]
    right = [(2.0, 0.0), (2.0, 1.0), *border[::-1], (2.0, 0.0)]
    kept = kept_points([left, right], tolerance=0.05)
    a, b = thin(left, kept), thin(right, kept)
    assert (1.001, 0.5) not in kept
    assert len(set(edges(a)) & set(edges(b))) == 1  # el límite común, igual por los dos lados
    assert len(outline([a, b])) == 1  # juntos forman una sola figura sin hueco


def test_public_map_has_real_departments_without_gaps():
    mapa = json.loads((ROOT / "data" / "gold" / "mapa" / "mapa_ligero.json").read_text("utf-8"))
    names = {t["nombre"] for t in mapa["territorios"]}
    assert len(names) == 32  # 31 departamentos continentales y Bogotá
    assert not names & set(DISTRITOS.values())
    # el borde que solo tiene un departamento es el mismo que solo tiene un municipio
    loose = [
        {side for side, n in Counter(s for x in mapa[key] for s in sides(x["d"])).items() if n == 1}
        for key in ("territorios", "municipios")
    ]
    assert loose[0] == loose[1]
