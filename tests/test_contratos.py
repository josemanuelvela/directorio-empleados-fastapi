"""Tests de los endpoints de /empleados/{id}/contratos."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.test_empleados import crear_contrato, crear_empleado

NO_ENCONTRADO = {"detail": "Empleado no encontrado"}
CONTRATO_VALIDO: dict[str, Any] = {
    "fecha_inicio": "2024-01-01",
    "fecha_fin": "2024-12-31",
    "salario_anual": 30000.0,
    "tipo": "temporal",
}


def contratos_del_empleado(
    client: TestClient, id_empleado: int
) -> list[dict[str, Any]]:
    """Devuelve los contratos de un empleado tras comprobar el 200."""
    respuesta = client.get(f"/empleados/{id_empleado}/contratos")
    assert respuesta.status_code == 200
    return respuesta.json()


# ---------- Registro ----------


def test_registrar_contrato_empleado_existente(client: TestClient) -> None:
    # CA-29
    crear_empleado(client)
    respuesta = client.post("/empleados/1/contratos", json=CONTRATO_VALIDO)
    esperado = {"id_contrato": 1, "id_empleado": 1, **CONTRATO_VALIDO}
    assert respuesta.status_code == 201
    assert respuesta.json() == esperado
    assert contratos_del_empleado(client, 1) == [esperado]


def test_contrato_sin_fecha_fin(client: TestClient) -> None:
    # CA-30
    crear_empleado(client)
    contrato = crear_contrato(client, 1, tipo="indefinido", fecha_fin=None)
    assert contrato["fecha_fin"] is None
    sin_clave = {k: v for k, v in CONTRATO_VALIDO.items() if k != "fecha_fin"}
    sin_clave["tipo"] = "indefinido"
    respuesta = client.post("/empleados/1/contratos", json=sin_clave)
    assert respuesta.status_code == 201
    assert respuesta.json()["fecha_fin"] is None


def test_contrato_fecha_fin_igual_a_inicio(client: TestClient) -> None:
    # CA-31
    crear_empleado(client)
    contrato = crear_contrato(
        client, 1, fecha_inicio="2024-01-01", fecha_fin="2024-01-01"
    )
    assert contrato["fecha_fin"] == "2024-01-01"


def test_contrato_fecha_fin_anterior_rechazada(client: TestClient) -> None:
    # CA-31
    crear_empleado(client)
    respuesta = client.post(
        "/empleados/1/contratos",
        json={
            **CONTRATO_VALIDO,
            "fecha_inicio": "2024-06-01",
            "fecha_fin": "2024-01-01",
        },
    )
    assert respuesta.status_code == 422
    assert contratos_del_empleado(client, 1) == []


@pytest.mark.parametrize("salario", [0, -1000])
def test_contrato_salario_no_positivo(client: TestClient, salario: int) -> None:
    # CA-32
    crear_empleado(client)
    respuesta = client.post(
        "/empleados/1/contratos", json={**CONTRATO_VALIDO, "salario_anual": salario}
    )
    assert respuesta.status_code == 422
    assert contratos_del_empleado(client, 1) == []


def test_contrato_tipo_practicas(client: TestClient) -> None:
    # CA-33
    crear_empleado(client)
    assert crear_contrato(client, 1, tipo="practicas")["tipo"] == "practicas"


@pytest.mark.parametrize("tipo", ["prácticas", "fijo"])
def test_contrato_tipo_invalido(client: TestClient, tipo: str) -> None:
    # CA-33
    crear_empleado(client)
    respuesta = client.post(
        "/empleados/1/contratos", json={**CONTRATO_VALIDO, "tipo": tipo}
    )
    assert respuesta.status_code == 422
    assert contratos_del_empleado(client, 1) == []


def test_contratos_ids_globales(client: TestClient) -> None:
    # CA-34
    crear_empleado(client)
    crear_empleado(client, nombre="Luis")
    assert crear_contrato(client, 1)["id_contrato"] == 1
    segundo = crear_contrato(client, 2)
    assert (segundo["id_contrato"], segundo["id_empleado"]) == (2, 2)
    assert crear_contrato(client, 1)["id_contrato"] == 3


def test_contrato_ignora_ids_del_cuerpo(client: TestClient) -> None:
    # CA-35
    crear_empleado(client)
    cuerpo = {**CONTRATO_VALIDO, "id_contrato": 77, "id_empleado": 5}
    respuesta = client.post("/empleados/1/contratos", json=cuerpo)
    assert respuesta.status_code == 201
    contrato = respuesta.json()
    assert contrato["id_contrato"] == 1
    assert contrato["id_empleado"] == 1


def test_contrato_empleado_inexistente(client: TestClient) -> None:
    # CA-36
    respuesta = client.post("/empleados/999/contratos", json=CONTRATO_VALIDO)
    assert respuesta.status_code == 404
    assert respuesta.json() == NO_ENCONTRADO


def test_contrato_empleado_de_baja(client: TestClient) -> None:
    # CA-37
    crear_empleado(client)
    client.delete("/empleados/1")
    respuesta = client.post("/empleados/1/contratos", json=CONTRATO_VALIDO)
    assert respuesta.status_code == 409
    assert respuesta.json() == {"detail": "El empleado está dado de baja"}
    assert contratos_del_empleado(client, 1) == []


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"salario_anual": 30000.0, "tipo": "temporal"},
        {"fecha_inicio": "2024-01-01", "tipo": "temporal"},
        {"fecha_inicio": "2024-01-01", "salario_anual": 30000.0},
        {**CONTRATO_VALIDO, "fecha_inicio": "2024-13-01"},
    ],
    ids=["sin_fecha_inicio", "sin_salario", "sin_tipo", "fecha_inexistente"],
)
def test_contrato_cuerpo_invalido(client: TestClient, cuerpo: dict[str, Any]) -> None:
    # CA-38
    crear_empleado(client)
    assert client.post("/empleados/1/contratos", json=cuerpo).status_code == 422
    assert contratos_del_empleado(client, 1) == []


def test_contrato_fecha_inicio_futura(client: TestClient) -> None:
    # CA-39
    crear_empleado(client)
    contrato = crear_contrato(client, 1, fecha_inicio="2999-01-01", fecha_fin=None)
    assert contrato["fecha_inicio"] == "2999-01-01"


# ---------- Listado ----------


def preparar_contratos(client: TestClient) -> None:
    """Empleado 1 con contratos A, B, C y empleado 2 con contrato D (CA-40 a CA-42)."""
    crear_empleado(client)
    crear_empleado(client, nombre="Luis")
    crear_contrato(client, 1, fecha_inicio="2000-01-01", fecha_fin="2000-12-31")
    crear_contrato(client, 1, fecha_inicio="2000-01-01", fecha_fin="2999-12-31")
    crear_contrato(client, 1, fecha_inicio="2000-01-01", fecha_fin=None)
    crear_contrato(client, 2, fecha_inicio="2000-01-01", fecha_fin="2000-06-30")


def test_listado_contratos_del_empleado(client: TestClient) -> None:
    # CA-40
    preparar_contratos(client)
    contratos = contratos_del_empleado(client, 1)
    assert [c["id_contrato"] for c in contratos] == [1, 2, 3]
    assert all(c["id_empleado"] == 1 for c in contratos)


def test_listado_contratos_vencidos(client: TestClient) -> None:
    # CA-41
    preparar_contratos(client)
    respuesta = client.get("/empleados/1/contratos", params={"vencidos": "true"})
    assert respuesta.status_code == 200
    assert [c["id_contrato"] for c in respuesta.json()] == [1]


def test_listado_contratos_no_vencidos(client: TestClient) -> None:
    # CA-42
    preparar_contratos(client)
    respuesta = client.get("/empleados/1/contratos", params={"vencidos": "false"})
    assert respuesta.status_code == 200
    assert [c["id_contrato"] for c in respuesta.json()] == [2, 3]


def test_listado_contratos_empleado_sin_contratos(client: TestClient) -> None:
    # CA-43
    crear_empleado(client)
    respuesta = client.get("/empleados/1/contratos")
    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listado_contratos_empleado_inexistente(client: TestClient) -> None:
    # CA-44
    respuesta = client.get("/empleados/999/contratos")
    assert respuesta.status_code == 404
    assert respuesta.json() == NO_ENCONTRADO


def test_listado_contratos_empleado_de_baja(client: TestClient) -> None:
    # CA-45
    crear_empleado(client)
    contrato = crear_contrato(client, 1)
    client.delete("/empleados/1")
    assert contratos_del_empleado(client, 1) == [contrato]


def test_listado_contratos_vencidos_no_booleano(client: TestClient) -> None:
    # CA-46
    crear_empleado(client)
    assert (
        client.get("/empleados/1/contratos", params={"vencidos": "quizas"}).status_code
        == 422
    )
