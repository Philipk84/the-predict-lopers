from collections import Counter

from dengue_ruta.extract.microdatos import NECESARIAS, contar


def test_los_microdatos_se_vuelven_conteos_sin_casos_del_exterior():
    filas = iter(
        [
            ["CONSECUTIVE", *NECESARIAS],
            ["1", "2025", "01", "210", "170", "05", "001"],
            ["2", "2025", "1", "210", "170", "5", "1"],
            ["3", "2025", "1", "210", "862", "01", "001"],
        ]
    )
    omitidos = Counter()
    assert dict(contar(filas, omitidos)) == {(2025, 1, 210, 5001): 2}
    assert omitidos["exterior"] == 1
