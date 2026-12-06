"""Carga y guardado de los datos en app/db/empleados.json."""

import json
import os
import tempfile
import threading
import time
from pathlib import Path

from pydantic import ValidationError

from app.models import Contrato, Empleado

RUTA_DATOS = Path(__file__).resolve().parent / "db" / "empleados.json"

empleados: list[Empleado] = []
contratos: list[Contrato] = []

INTENTOS_REEMPLAZO = 5

cerrojo = threading.Lock()


def pausa(segundos: float) -> None:
    """Espera el tiempo indicado entre dos intentos de sustitución del fichero."""
    time.sleep(segundos)


def cargar() -> None:
    """Carga los empleados y contratos del fichero de datos en memoria."""
    empleados.clear()
    contratos.clear()
    if not RUTA_DATOS.exists():
        return
    try:
        datos = json.loads(RUTA_DATOS.read_text(encoding="utf-8"))
        if not (
            isinstance(datos, dict)
            and isinstance(datos.get("empleados"), list)
            and isinstance(datos.get("contratos"), list)
        ):
            raise ValueError("estructura inesperada")
        nuevos_empleados = [Empleado.model_validate(e) for e in datos["empleados"]]
        nuevos_contratos = [Contrato.model_validate(c) for c in datos["contratos"]]
    except (ValueError, ValidationError) as error:
        raise ValueError(
            f"Fichero de datos corrupto: {RUTA_DATOS} ({error})"
        ) from error
    empleados.extend(nuevos_empleados)
    contratos.extend(nuevos_contratos)


def guardar() -> None:
    """Guarda los empleados y contratos en memoria en el fichero de datos."""
    datos = {
        "empleados": [e.model_dump(mode="json") for e in empleados],
        "contratos": [c.model_dump(mode="json") for c in contratos],
    }
    RUTA_DATOS.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=RUTA_DATOS.parent, delete=False
    ) as temporal:
        ruta_temporal = Path(temporal.name)
        try:
            temporal.write(texto)
        except BaseException:
            temporal.close()
            ruta_temporal.unlink(missing_ok=True)
            raise
    try:
        for intento in range(1, INTENTOS_REEMPLAZO + 1):
            try:
                os.replace(ruta_temporal, RUTA_DATOS)
                return
            except PermissionError:
                if intento == INTENTOS_REEMPLAZO:
                    raise
                pausa(0.05 * intento)
    except BaseException:
        ruta_temporal.unlink(missing_ok=True)
        raise
