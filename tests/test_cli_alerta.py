import pytest

from dengue_ruta import cli
from dengue_ruta.config import Paths


def test_alerta_corre_los_pasos_en_orden():
    nombres = [nombre for nombre, _ in cli.alerta_pasos(Paths())]
    assert nombres == [
        "modelo por municipio",
        "cruce de contornos con DIVIPOLA",
        "contornos ligeros del mapa",
        "modelo por departamento",
    ]
    con_descarga = [nombre for nombre, _ in cli.alerta_pasos(Paths(), descargar=True)]
    assert con_descarga[:2] == ["casos por municipio y DIVIPOLA", "contornos municipales"]
    assert con_descarga[2:] == nombres


def test_sin_shapely_se_omite_solo_el_mapa_ligero(monkeypatch, capsys):
    hechos = []

    def falta_shapely():
        raise ModuleNotFoundError("No module named 'shapely'", name="shapely")

    pasos = [("a", lambda: hechos.append("a")), ("mapa", falta_shapely),
             ("b", lambda: hechos.append("b"))]  # fmt: skip
    monkeypatch.setattr(cli, "alerta_pasos", lambda paths, descargar=False: pasos)
    assert cli.main(["alerta"]) == 0
    assert hechos == ["a", "b"]
    assert "falta shapely" in capsys.readouterr().out


def test_otro_modulo_faltante_no_se_oculta(monkeypatch):
    def falta_otro():
        raise ModuleNotFoundError("No module named 'otro'", name="otro")

    monkeypatch.setattr(cli, "alerta_pasos", lambda paths, descargar=False: [("x", falta_otro)])
    with pytest.raises(ModuleNotFoundError):
        cli.main(["alerta"])
