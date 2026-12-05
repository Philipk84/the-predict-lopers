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
