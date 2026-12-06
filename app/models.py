"""Modelos Pydantic y enumerados de empleados y contratos."""

from datetime import date
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, EmailStr, Field, StringConstraints, model_validator


class Cargo(StrEnum):
    """Cargos posibles de un empleado."""

    desarrollador = "desarrollador"
    analista = "analista"
    manager = "manager"
    soporte = "soporte"


class TipoContrato(StrEnum):
    """Tipos posibles de contrato laboral."""

    indefinido = "indefinido"
    temporal = "temporal"
    practicas = "practicas"


class EmpleadoCrear(BaseModel):
    """Datos que envía el cliente para crear o actualizar un empleado."""

    nombre: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    email: EmailStr
    cargo: Cargo


class Empleado(EmpleadoCrear):
    """Empleado tal como lo devuelve la API."""

    id: int
    activo: bool = True


class ContratoCrear(BaseModel):
    """Datos que envía el cliente para registrar un contrato."""

    fecha_inicio: date
    fecha_fin: date | None = None
    salario_anual: float = Field(gt=0, allow_inf_nan=False)
    tipo: TipoContrato

    @model_validator(mode="after")
    def comprobar_fechas(self) -> Self:
        """Exige que fecha_fin sea igual o posterior a fecha_inicio."""
        if self.fecha_fin is not None and self.fecha_fin < self.fecha_inicio:
            raise ValueError("fecha_fin debe ser igual o posterior a fecha_inicio")
        return self


class Contrato(ContratoCrear):
    """Contrato tal como lo devuelve la API."""

    id_contrato: int
    id_empleado: int
