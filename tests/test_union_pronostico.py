import pandas as pd

from dengue_ruta import pipeline
from dengue_ruta.models import forecast
from dengue_ruta.quality import has_errors
from fakes import write_casos, write_clima


def test_union_y_pronostico_de_punta_a_punta(paths):
    write_casos(paths)
    write_clima(paths)
    results = pipeline.run(paths, database=False)
    assert list(results) == ["casos", "clima", "union"]  # sin cohorte se omite la clínica
    assert not any(has_errors(checks) for checks in results.values())
    serie = pd.read_csv(paths.gold / "series_semanales.csv")
    assert len(serie) == 156
    assert (serie["precipitacion_mm"] == 7).all()

    summary = forecast.run(paths.gold)
    assert set(summary["prueba_2024"]) == {"persistencia", "poisson_historia", "poisson_clima"}
    assert len(pd.read_csv(paths.gold / "pronosticos.csv")) == 52


def test_las_variables_no_usan_la_semana_que_se_predice():
    serie = pd.DataFrame(
        {"ano": 2022, "semana": range(1, 13), "conteo": range(100, 112),
         "precipitacion_mm": 1.0, "temperatura_media": 23.0}
    )
    fila = forecast.build_features(serie).iloc[0]
    assert fila["observado"] == fila["persistencia"] + 1
