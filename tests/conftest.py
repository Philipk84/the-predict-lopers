"""Datos INVENTADOS para las pruebas (no son cifras reales)."""

import shutil

import pytest

from dengue_ruta.config import Paths


@pytest.fixture
def paths(tmp_path):
    shutil.copytree(Paths().sql, tmp_path / "sql")
    return Paths(root=tmp_path)
