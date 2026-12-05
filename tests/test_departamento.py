from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from dengue_ruta.config import Paths
from dengue_ruta.datos import municipios as datos
from dengue_ruta.models import departamento

ROOT = Path(__file__).resolve().parents[1]
SALUD = {"nombre": "Prueba", "institucion": "IPS", "profesion": ""}


def serie(codigos: list[str], casos: np.ndarray) -> datos.Series:
    lugares = pd.DataFrame(
        {
            "cod": codigos,
            "nombre": codigos,
            "departamento": [c[:2] for c in codigos],
            "lat": np.arange(len(codigos), dtype=float),
            "lon": np.zeros(len(codigos)),
        }
    )
    return datos.Series(lugares, datos.calendar(), casos)


def test_el_departamento_es_la_suma_de_sus_municipios_con_los_distritos_dentro():
    semanas = len(datos.calendar())
    rng = np.random.default_rng(0)
    codigos = ["76001", "76109", "76520", "47001", "47189", "11001"]  # Cali, Buenaventura, ...
    casos = rng.poisson(5, (len(codigos), semanas)).astype(float)
    deps = departamento.series_departamentos(serie(codigos, casos))
    por_nombre = dict(zip(deps.municipios["nombre"], deps.casos, strict=True))
    assert np.array_equal(por_nombre["Valle del Cauca"], casos[:3].sum(axis=0))
    assert np.array_equal(por_nombre["Magdalena"], casos[3:5].sum(axis=0))
    assert np.array_equal(por_nombre["Bogotá D.C."], casos[5])
    assert deps.casos.sum() == casos.sum()


def test_un_codigo_de_departamento_desconocido_no_pasa_en_silencio():
    casos = np.zeros((1, len(datos.calendar())))
    with pytest.raises(ValueError):
        departamento.series_departamentos(serie(["00001"], casos))


def test_misma_regla_de_brote_en_los_dos_niveles():
    """Un departamento de un solo municipio da la misma tabla que ese municipio."""
    casos = np.random.default_rng(1).poisson(8, (1, len(datos.calendar()))).astype(float)
    mun = datos.build_table(serie(["05001"], casos))
    dep = datos.build_table(departamento.series_departamentos(serie(["05001"], casos)))
    columnas = ["ano", "semana", "casos_ultimas_4", "limite", "en_brote_hoy", "brote"]
    pd.testing.assert_frame_equal(mun[columnas], dep[columnas])


@pytest.fixture(scope="module")
def resultados():
    paths = Paths()
    dep = paths.gold / "departamento" / "probabilidades_departamento.csv"
    if not dep.is_file():
        pytest.skip("Falta ejecutar python -m dengue_ruta.models.departamento")
    series, _ = datos.load(paths.raw)
    return pd.read_csv(dep, dtype={"cod": str}), series


def test_los_casos_publicados_coinciden_con_la_suma_municipal(resultados):
    dep, series = resultados
    semanas = series.semanas.reset_index(drop=True)
    columna = {k: i for i, k in enumerate(semanas.itertuples(index=False, name=None))}
    codigos = series.municipios["cod"].str[:2].to_numpy()
    for fila in dep.sample(60, random_state=0).itertuples():
        t = columna[(fila.ano, fila.semana)]
        suma = series.casos[codigos == fila.cod, t - 3 : t + 1].sum()
        despues = series.casos[codigos == fila.cod, t + 1 : t + 5].sum()
        assert fila.casos_ultimas_4 == suma, fila.territorio
        assert fila.casos_proximas_4 == despues, fila.territorio


def test_departamentos_y_municipios_tienen_las_mismas_semanas(resultados):
    dep, _ = resultados
    ruta = Paths().gold / "brote" / "probabilidades_brote.csv"
    mun = pd.read_csv(ruta, usecols=["ano", "semana"])
    semanas_dep = set(zip(dep["ano"], dep["semana"], strict=True))
    assert semanas_dep == set(zip(mun["ano"], mun["semana"], strict=True))


def test_pagina_por_departamento_carga_y_permite_revelar():
    pagina = AppTest.from_file(str(ROOT / "app" / "pages" / "4_Hoy.py"), default_timeout=60)
    pagina.session_state["salud"] = SALUD
    assert not pagina.run().exception
    assert "2023 y 2024" in pagina.info[0].value
    pagina.toggle(key="revelar").set_value(True).run()
    assert not pagina.exception
    assert any("Municipios: se cumplieron" in m.value for m in pagina.markdown)


def test_la_semana_inicial_es_la_ultima_con_resultado_conocido():
    pagina = AppTest.from_file(str(ROOT / "app" / "pages" / "4_Hoy.py"), default_timeout=60)
    pagina.session_state["salud"] = SALUD
    pagina.run()
    assert pagina.select_slider(key="semana_aviso").value == "2024-48"


def test_la_pagina_por_departamento_muestra_el_contraste_con_el_ins():
    pagina = AppTest.from_file(str(ROOT / "app" / "pages" / "4_Hoy.py"), default_timeout=60)
    pagina.session_state["salud"] = SALUD
    assert not pagina.run().exception
    texto = " ".join(m.value for m in pagina.markdown)
    assert "Coinciden 32 de 37 territorios" in texto
    assert any("otra fecha y otra fuente" in c.value for c in pagina.caption)


def test_el_grafico_marca_brote_con_la_misma_regla_que_el_modelo(resultados):
    dep, _ = resultados
    serie = pd.read_csv(
        Paths().gold / "departamento" / "serie_departamento.csv", dtype={"cod": str}
    ).set_index(["cod", "ano", "semana"])
    anos, numeros = serie.index.get_level_values(1), serie.index.get_level_values(2)
    semanas = sorted(set(zip(anos, numeros, strict=True)))
    despues = {k: semanas[i + 4] for i, k in enumerate(semanas[:-4])}
    for fila in dep.sample(80, random_state=1).itertuples():
        a, s = despues[(fila.ano, fila.semana)]
        final = serie.loc[(fila.cod, a, s)]
        assert final["casos_4"] == fila.casos_proximas_4
        assert departamento.hubo_brote(final["casos_4"], final["limite_4"]) == bool(fila.brote)


def test_el_grafico_y_la_tabla_del_ins_cargan_con_lo_que_paso():
    pagina = AppTest.from_file(str(ROOT / "app" / "pages" / "4_Hoy.py"), default_timeout=60)
    pagina.session_state["salud"] = SALUD
    pagina.run()
    pagina.toggle(key="revelar").set_value(True).run()
    pagina.selectbox(key="grafico_territorio").set_value("Todo el país").run()
    assert not pagina.exception
    assert "Casos semanales y avisos" in [h.value for h in pagina.subheader]
    assert pagina.table[0].value.to_numpy().sum() == 37


def test_el_grafico_municipal_marca_brote_con_la_misma_regla_que_el_modelo():
    paths = Paths()
    archivo = paths.gold / "brote" / "probabilidades_brote.csv"
    if not archivo.is_file():
        pytest.skip("Falta ejecutar python -m dengue_ruta.models.brote")
    mun = pd.read_csv(archivo, dtype={"cod": str})
    series, _ = datos.load(paths.raw)
    fila_de = {c: i for i, c in enumerate(series.municipios["cod"])}
    for fila in mun.sample(40, random_state=2).itertuples():
        i = fila_de[fila.cod]
        serie_mun = departamento.serie_filas(
            series.casos[i : i + 1], [fila.cod], [fila.cod], series.semanas
        ).reset_index(drop=True)
        misma = (serie_mun["ano"] == fila.ano) & (serie_mun["semana"] == fila.semana)
        t = serie_mun.index[misma][0]
        final = serie_mun.loc[t + 4]
        assert serie_mun.loc[t, "casos_4"] == fila.casos_ultimas_4
        assert final["casos_4"] == fila.casos_proximas_4
        assert departamento.hubo_brote(final["casos_4"], final["limite_4"]) == bool(fila.brote)


def test_la_pagina_por_municipio_muestra_el_grafico_con_lo_que_paso():
    pagina = AppTest.from_file(str(ROOT / "app" / "pages" / "3_Mapa.py"), default_timeout=90)
    pagina.session_state["salud"] = SALUD
    assert not pagina.run().exception
    pagina.toggle(key="revelar").set_value(True).run()
    caja = pagina.selectbox(key="grafico_municipio")
    caja.select_index(1).run()  # otro municipio, calculado al momento
    assert not pagina.exception
    assert any("Casos semanales y avisos" in m.value for m in pagina.markdown)
