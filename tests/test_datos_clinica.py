import pandas as pd

from dengue_ruta import pipeline
from dengue_ruta.datos import clinica

SINTOMAS = (
    "CNS_headache", "CNS_retro_orbital_pain", "MS_myalgia", "MS_arthralgia", "GIT_nausea",
    "Cutaneous_rash", "GIT_vomiting", "GIT_abdominal_pain", "Hema_bleeding_tendency",
    "Resp_dyspnea", "CC_chills_rigor", "GIT_diarrhea", "Resp_cough", "Resp_sore_throat",
    "Resp_runny_nose",
)


def test_clinica_conserva_desconocidos_y_excluye_laboratorio(paths, monkeypatch):
    base = {"Gender": "Female", "Exact_Days_fever": "3", "VitalSign_Temp": "38.2",
            "Result_platelet": "100", "PastHO_diabetes": "No", "PastHO_hypertension": "Yes",
            **dict.fromkeys(SINTOMAS, "Yes")}
    raw = pd.DataFrame(
        [
            base | {"PEID": "1", "AgeEnrol": "30.5", "CNS_headache": "Do not know",
                    "ConfirmDengue_YesNo_FourCriteria": "Confirmed dengue"},
            base | {"PEID": "2", "AgeEnrol": "41", "ConfirmDengue_YesNo_FourCriteria": "No dengue"},
            base | {"PEID": "3", "AgeEnrol": "12", "ConfirmDengue_YesNo_FourCriteria": "No dengue"},
        ]
    )
    paths.clinica.mkdir(parents=True)
    (paths.clinica / "dengue-data-05.xls").touch()
    monkeypatch.setattr(clinica.pd, "read_excel", lambda *args, **kwargs: raw)

    pipeline.run(paths, "clinica", database=False)
    monkeypatch.undo()
    x, y = clinica.load_training(paths.gold)

    assert list(y) == [1, 0]
    assert pd.isna(x["dolor_cabeza"].iloc[0])
    gold = pd.read_csv(paths.gold / "clinica" / "casos_clinicos.csv")
    assert not [c for c in gold.columns if "platelet" in c.lower()]
