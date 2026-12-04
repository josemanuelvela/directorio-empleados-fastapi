"""Carga y guardado de los datos en app/db/empleados.json."""

from pathlib import Path

RUTA_DATOS = Path(__file__).resolve().parent / "db" / "empleados.json"


def cargar() -> None:
    """Carga los empleados y contratos del fichero de datos en memoria."""
    pass


def guardar() -> None:
    """Guarda los empleados y contratos en memoria en el fichero de datos."""
    pass
