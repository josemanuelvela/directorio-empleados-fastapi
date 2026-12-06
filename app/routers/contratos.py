"""Endpoints de contratos de un empleado."""

from datetime import date

from fastapi import APIRouter, HTTPException

from app import storage
from app.models import Contrato, ContratoCrear
from app.routers.empleados import buscar_empleado

router = APIRouter(prefix="/empleados/{id}/contratos", tags=["contratos"])


def hoy() -> date:
    """Devuelve el día de hoy (sustituible en los tests)."""
    return date.today()


@router.post("", response_model=Contrato, status_code=201)
def crear_contrato(id: int, datos: ContratoCrear) -> Contrato:
    """Registra un contrato para un empleado activo."""
    with storage.cerrojo:
        empleado = buscar_empleado(id)
        if not empleado.activo:
            raise HTTPException(status_code=409, detail="El empleado está dado de baja")
        siguiente = max((c.id_contrato for c in storage.contratos), default=0) + 1
        contrato = Contrato(id_contrato=siguiente, id_empleado=id, **datos.model_dump())
        storage.contratos.append(contrato)
        storage.guardar()
        return contrato


@router.get("", response_model=list[Contrato])
def listar_contratos(id: int, vencidos: bool | None = None) -> list[Contrato]:
    """Lista los contratos del empleado, filtrando opcionalmente por vencidos."""
    buscar_empleado(id)
    dia = hoy()
    return [
        c
        for c in sorted(storage.contratos, key=lambda c: c.id_contrato)
        if c.id_empleado == id
        and (
            vencidos is None
            or (c.fecha_fin is not None and c.fecha_fin < dia) == vencidos
        )
    ]
