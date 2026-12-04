"""Punto de entrada de la API: crea la aplicación FastAPI."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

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
