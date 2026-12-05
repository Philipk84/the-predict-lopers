import pandas as pd

from dengue_ruta import pipeline
from dengue_ruta.models import forecast
from dengue_ruta.quality import has_errors
from fakes import write_casos, write_clima


def test_union_y_pronostico_de_punta_a_punta(paths, monkeypatch):
    monkeypatch.setattr(forecast, "HORIZONTES", (1,))
    write_casos(paths)
    write_clima(paths)
    results = pipeline.run(paths, database=False)
    assert list(results) == ["casos", "clima", "union"]  # sin cohorte se omite la clínica
    assert not any(has_errors(checks) for checks in results.values())
    serie = pd.read_csv(paths.gold / "series_semanales.csv")
    assert len(serie) == 156
    assert (serie["precipitacion_mm"] == 7).all()

    summary = forecast.run(paths.gold)
    assert set(summary["prueba_2024"]) == set(forecast.ORDEN)
    assert summary["modelo_seleccionado"] in forecast.ORDEN
    assert len(pd.read_csv(paths.gold / "pronosticos.csv")) == 52


def serie_creciente(semanas):
    return pd.DataFrame(
        {
            "ano": [2022] * 52 + [2023] * (semanas - 52),
            "semana": [i % 52 + 1 for i in range(semanas)],
            "conteo": range(100, 100 + semanas),
            "precipitacion_mm": 1.0,
            "temperatura_media": 23.0,
        }
    )


def test_las_variables_no_usan_la_semana_que_se_predice():
    fila = forecast.build_features(serie_creciente(60), horizon=2).iloc[0]
    assert fila["observado"] == fila["persistencia"] + 2


def test_el_futuro_no_cambia_pronosticos_anteriores():
    original = serie_creciente(60)
    alterada = original.copy()
    alterada.loc[56:, "conteo"] = 5000
    antes, despues = (
        forecast.walk_forward(forecast.build_features(serie), 2023).head(3)
        for serie in (original, alterada)
    )
    columnas = list(forecast.ORDEN)
    pd.testing.assert_frame_equal(antes[columnas], despues[columnas])
