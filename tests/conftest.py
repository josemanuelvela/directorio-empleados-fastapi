"""Fixtures comunes: fichero de datos temporal y cliente con lifespan."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app


@pytest.fixture(autouse=True)
def ruta_datos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Apunta el almacenamiento a un fichero temporal inexistente."""
    ruta = tmp_path / "empleados.json"
    monkeypatch.setattr(storage, "RUTA_DATOS", ruta)
    return ruta


@pytest.fixture
def client(ruta_datos: Path) -> Iterator[TestClient]:
    """Cliente con lifespan ejecutado sobre el fichero temporal."""
    with TestClient(app) as client:
        yield client


@pytest.fixture
def client_sin_excepciones(ruta_datos: Path) -> Iterator[TestClient]:
    """Cliente que devuelve un 500 en vez de relanzar las excepciones del servidor."""
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
