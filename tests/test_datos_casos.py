import pandas as pd

from dengue_ruta import pipeline
from dengue_ruta.quality import has_errors
from fakes import write_casos


def test_casos_quedan_en_una_fila_por_semana(paths):
    write_casos(paths)
    results = pipeline.run(paths, "casos", database=False)
    assert not has_errors(results["casos"])
    gold = pd.read_csv(paths.gold / "casos_semanales.csv")
    assert len(gold) == 156
    assert gold["fecha_inicio"].iloc[0] == "2022-01-02"
