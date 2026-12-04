import pandas as pd

from dengue_ruta import pipeline
from fakes import write_clima


def test_clima_suma_lluvia_de_siete_dias_aunque_falte_ideam(paths):
    write_clima(paths)
    pipeline.run(paths, "clima", database=False)
    gold = pd.read_csv(paths.gold / "clima_semanal.csv")
    assert (gold["dias_clima"] == 7).all()
    assert (gold["precipitacion_mm"] == 7).all()
    assert (gold["ideam_dias_precipitacion"] == 0).all()
