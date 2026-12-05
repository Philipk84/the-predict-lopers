import json

from dengue_ruta.config import Paths
from dengue_ruta.models.actual import DEPARTAMENTOS


def test_san_andres_esta_en_el_mapa_dentro_de_su_recuadro():
    geo = json.loads((Paths().gold / "mapa" / "mapa_ligero.json").read_text(encoding="utf-8"))
    r = geo["recuadro"]
    assert "fuera de escala" in r["texto"]
    territorios = {t["nombre"]: t for t in geo["territorios"]}
    assert set(DEPARTAMENTOS.values()) <= set(territorios)  # todos los departamentos se dibujan
    x0, y0, x1, y1 = territorios["Archipiélago de San Andrés"]["caja"]
    assert r["x"] <= x0 and x1 <= r["x"] + r["w"] and r["y"] <= y0 and y1 <= r["y"] + r["h"]
    islas = {m["cod"] for m in geo["municipios"] if m["territorio"] == "Archipiélago de San Andrés"}
    assert islas == {"88001", "88564"}
    for nombre, t in territorios.items():  # ningún otro territorio cae en el recuadro
        if nombre != "Archipiélago de San Andrés":
            a0, b0, a1, b1 = t["caja"]
            assert a1 < r["x"] or a0 > r["x"] + r["w"] or b1 < r["y"] or b0 > r["y"] + r["h"], nombre
