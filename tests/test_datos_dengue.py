import pandas as pd

from dengue_ruta import warehouse
from dengue_ruta.datos import dengue


def _brasil(**cambios):
    """Una notificación inventada: adulta con fiebre y PCR positiva al segundo día."""
    fila = dict.fromkeys(dengue.COLUMNAS_BRASIL, "")
    fila |= dict.fromkeys(
        ("FEBRE", "MIALGIA", "CEFALEIA", "EXANTEMA", "VOMITO", "NAUSEA", "ARTRALGIA",
         "DOR_RETRO", "DIABETES", "HIPERTENSA"), "2")
    fila |= {"DT_SIN_PRI": "2026-03-01", "DT_NOTIFIC": "2026-03-03", "SG_UF_NOT": "29",
             "NU_IDADE_N": "4030", "CS_SEXO": "F", "FEBRE": "1", "CLASSI_FIN": "10",
             "RESUL_PCR_": "1", "DT_PCR": "2026-03-03"}
    return fila | cambios


def test_dataset_unico_etiqueta_por_laboratorio_y_empareja(paths):
    negativa = {"CLASSI_FIN": "8", "RESUL_PCR_": "2"}
    filas = [
        _brasil(),
        _brasil(),
        _brasil(**negativa),
        _brasil(**negativa, SG_UF_NOT="35"),  # sin positivo del mismo estado: no entra
        _brasil(**negativa, RESUL_SORO="1"),  # otra prueba positiva: no es negativo
        _brasil(**negativa, DT_PCR="2026-03-20"),  # prueba tardía: no sirve
        _brasil(**negativa, NU_IDADE_N="4012"),  # menor de edad
        _brasil(**negativa, FEBRE=""),  # síntoma desconocido
    ]
    ruta = dengue.ruta_brasil(paths)
    ruta.parent.mkdir(parents=True)
    pd.DataFrame(filas).to_csv(ruta, index=False)
    cohorte = paths.gold / "clinica" / "casos_clinicos.csv"
    cohorte.parent.mkdir(parents=True)
    persona = {"id": 1, "dengue": 0, "sexo": "M", **dict.fromkeys(dengue.FEATURES, 0)}
    del persona["mujer"], persona["fiebre"]
    pd.DataFrame([persona]).to_csv(cohorte, index=False)

    con = warehouse.connect(None)
    dengue.run(paths, con, total=11)
    con.close()
    datos = dengue.load_training(paths.gold)

    assert list(datos["origen"]) == ["malasia", "brasil", "brasil"]
    assert sorted(datos["dengue"].iloc[1:]) == [0, 1]  # un negativo y su pareja
    assert datos["fiebre"].iloc[0] == 1  # la cohorte solo incluyó personas con fiebre
    assert list(datos.columns) == ["origen", "confirmacion", "dengue", *dengue.FEATURES]
