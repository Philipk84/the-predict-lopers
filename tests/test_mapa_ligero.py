import json
import re
from collections import Counter
from pathlib import Path

from dengue_ruta.datos.mapa_ligero import edges, kept_points, outline, thin
from dengue_ruta.models.actual import DEPARTAMENTOS, DISTRITOS

ROOT = Path(__file__).resolve().parents[1]


def sides(path: str):
    for part in re.findall(r"M([^Z]+)Z", path):
        points = [tuple(map(float, p.split(","))) for p in part.split("L")]
        yield from edges([*points, points[0]])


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
    assert len(names) == 33  # 32 departamentos y Bogotá
    assert not names & set(DISTRITOS.values())
    # el borde que solo tiene un departamento es el mismo que solo tiene un municipio
    loose = [
        {side for side, n in Counter(s for x in mapa[key] for s in sides(x["d"])).items() if n == 1}
        for key in ("territorios", "municipios")
    ]
    assert loose[0] == loose[1]


def test_san_andres_esta_en_el_mapa_dentro_de_su_recuadro():
    archivo = ROOT / "data" / "gold" / "mapa" / "mapa_ligero.json"
    geo = json.loads(archivo.read_text(encoding="utf-8"))
    r = geo["recuadro"]
    assert "fuera de escala" in r["texto"]
    territorios = {t["nombre"]: t for t in geo["territorios"]}
    assert set(DEPARTAMENTOS.values()) <= set(territorios)  # todos los departamentos se dibujan
    x0, y0, x1, y1 = territorios["Archipiélago de San Andrés"]["caja"]
    assert r["x"] <= x0 and x1 <= r["x"] + r["w"] and r["y"] <= y0 and y1 <= r["y"] + r["h"]
    san_andres = "Archipiélago de San Andrés"
    islas = {m["cod"] for m in geo["municipios"] if m["territorio"] == san_andres}
    assert islas == {"88001", "88564"}
    for nombre, t in territorios.items():  # ningún otro territorio cae en el recuadro
        if nombre != "Archipiélago de San Andrés":
            a0, b0, a1, b1 = t["caja"]
            fuera_x = a1 < r["x"] or a0 > r["x"] + r["w"]
            assert fuera_x or b1 < r["y"] or b0 > r["y"] + r["h"], nombre
