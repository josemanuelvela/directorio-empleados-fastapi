"""Endpoints de empleados."""

from fastapi import APIRouter, HTTPException

from app import storage
from app.models import Cargo, Empleado, EmpleadoCrear

router = APIRouter(prefix="/empleados", tags=["empleados"])


def buscar_empleado(id_empleado: int) -> Empleado:
    """Devuelve el empleado con ese id o lanza 404."""
    for empleado in storage.empleados:
        if empleado.id == id_empleado:
            return empleado
    raise HTTPException(status_code=404, detail="Empleado no encontrado")


@router.post("", response_model=Empleado, status_code=201)
def crear_empleado(datos: EmpleadoCrear) -> Empleado:
    """Da de alta un empleado activo con el siguiente id."""
    with storage.cerrojo:
        siguiente = max((e.id for e in storage.empleados), default=0) + 1
        empleado = Empleado(id=siguiente, **datos.model_dump())
        storage.empleados.append(empleado)
        storage.guardar()
        return empleado


@router.get("", response_model=list[Empleado])
def listar_empleados(
    cargo: Cargo | None = None, activo: bool | None = None
) -> list[Empleado]:
    """Lista los empleados, filtrando opcionalmente por cargo y estado."""
    return [
        e
        for e in sorted(storage.empleados, key=lambda e: e.id)
        if (cargo is None or e.cargo == cargo)
        and (activo is None or e.activo == activo)
    ]


@router.get("/{id}", response_model=Empleado)
def obtener_empleado(id: int) -> Empleado:
    """Devuelve el empleado con el id indicado."""
    return buscar_empleado(id)


@router.put("/{id}", response_model=Empleado)
def actualizar_empleado(id: int, datos: EmpleadoCrear) -> Empleado:
    """Sustituye nombre, email y cargo del empleado."""
    with storage.cerrojo:
        empleado = buscar_empleado(id)
        empleado.nombre = datos.nombre
        empleado.email = datos.email
        empleado.cargo = datos.cargo
        storage.guardar()
        return empleado


@router.delete("/{id}", response_model=Empleado)
def dar_de_baja_empleado(id: int) -> Empleado:
    """Da de baja lógica al empleado (activo=false)."""
    with storage.cerrojo:
        empleado = buscar_empleado(id)
        empleado.activo = False
        storage.guardar()
        return empleado
