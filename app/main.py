"""Punto de entrada de la API: crea la aplicación FastAPI."""

import math
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import storage
from app.routers import contratos, empleados


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Carga los datos al arrancar."""
    storage.cargar()
    yield


app = FastAPI(title="Directorio de empleados y contratos", lifespan=lifespan)
app.include_router(empleados.router)
app.include_router(contratos.router)


def sustituir_no_representables(valor: Any) -> Any:
    """Pasa a texto los float no finitos y las cadenas no codificables en UTF-8."""
    if isinstance(valor, float) and not math.isfinite(valor):
        if math.isnan(valor):
            return "NaN"
        return "Infinity" if valor > 0 else "-Infinity"
    if isinstance(valor, str):
        return valor.encode("utf-8", "backslashreplace").decode("utf-8")
    if isinstance(valor, dict):
        return {
            sustituir_no_representables(clave): sustituir_no_representables(v)
            for clave, v in valor.items()
        }
    if isinstance(valor, list | tuple):
        return [sustituir_no_representables(v) for v in valor]
    return valor


@app.exception_handler(RequestValidationError)
async def manejar_error_validacion(
    _peticion: Request, error: RequestValidationError
) -> JSONResponse:
    """Devuelve el 422 habitual sin valores que no se puedan serializar a JSON."""
    detalle = sustituir_no_representables(jsonable_encoder(error.errors()))
    return JSONResponse(status_code=422, content={"detail": detalle})
