"""Rutas del repositorio y alcance del MVP."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

MUNICIPIO = "76001"  # Santiago de Cali (DIVIPOLA)
EVENTO_DENGUE = "210"  # evento SIVIGILA
LATITUD, LONGITUD = 3.4516, -76.5320
CLIMA_INICIO = date(2021, 12, 1)
CLIMA_FIN = date(2024, 12, 31)

ANOS_DESARROLLO = (2022, 2023)
ANO_PRUEBA = 2024

SOCRATA = "https://www.datos.gov.co/resource"
SIVIGILA_DATASET = "wns8-p38i"
IDEAM_DATASETS = {"precipitacion": "s54a-sgyg", "temperatura": "sbwg-7ju4"}
ERA5_URL = "https://archive-api.open-meteo.com/v1/archive"


@dataclass(frozen=True)
class Paths:
    root: Path = Path(__file__).resolve().parents[2]

    @property
    def raw(self) -> Path:
        return self.root / "data" / "raw"

    @property
    def gold(self) -> Path:
        return self.root / "data" / "gold"

    @property
    def sql(self) -> Path:
        return self.root / "sql"

    @property
    def bodega(self) -> Path:
        return self.root / "data" / "dengue.duckdb"

    @property
    def app_db(self) -> Path:
        return self.root / "data" / "app.db"

    @property
    def sivigila(self) -> Path:
        return self.raw / "sivigila_cali.csv"

    @property
    def era5(self) -> Path:
        return self.raw / "era5_cali.csv"

    @property
    def ideam(self) -> Path:
        return self.raw / "ideam_cali_diario.csv"

    @property
    def clinica(self) -> Path:
        return self.raw / "clinica"
