"""Contornos municipales de Colombia (geoBoundaries ADM2, fuente DANE, CC BY 4.0).

Uso: python -m dengue_ruta.extract.limites
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from dengue_ruta.config import Paths
from dengue_ruta.extract.http import record_source

URL = (
    "https://www.geoboundaries.org/data/snapshots/"
    "1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/"
    "gbOpen/COL/ADM2/geoBoundaries-COL-ADM2_simplified.geojson"
)


def download(path: Path) -> int:
    # el sitio rechaza el identificador por defecto de urllib; se envía uno genérico
    request = urllib.request.Request(URL, headers={"User-Agent": "open-data-client/1.0"})
    with urllib.request.urlopen(request, timeout=300) as response:
        content = response.read()
    features = len(json.loads(content)["features"])  # falla si no es un GeoJSON completo
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    record_source(path, URL, {}, features)
    return features


if __name__ == "__main__":
    print(download(Paths().raw / "mapa" / "municipios_geoboundaries.geojson"))
