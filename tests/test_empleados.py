"""Tests de los endpoints de /empleados y de su persistencia."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app

NO_ENCONTRADO = {"detail": "Empleado no encontrado"}


def crear_empleado(client: TestClient, **cambios: Any) -> dict[str, Any]:
    """Crea un empleado válido (sobrescribible) y devuelve su JSON."""
    datos: dict[str, Any] = {
        "nombre": "Ana López",
        "email": "ana@empresa.com",
        "cargo": "desarrollador",
    }
    datos.update(cambios)
    respuesta = client.post("/empleados", json=datos)
    assert respuesta.status_code == 201
    return respuesta.json()


def crear_contrato(
    client: TestClient, id_empleado: int, **cambios: Any
) -> dict[str, Any]:
    """Crea un contrato válido (sobrescribible) y devuelve su JSON."""
    datos: dict[str, Any] = {
        "fecha_inicio": "2024-01-01",
        "fecha_fin": "2024-12-31",
        "salario_anual": 30000.0,
        "tipo": "temporal",
    }
    datos.update(cambios)
    respuesta = client.post(f"/empleados/{id_empleado}/contratos", json=datos)
    assert respuesta.status_code == 201
    return respuesta.json()


def leer_fichero() -> dict[str, Any]:
    """Lee el fichero de datos temporal."""
    return json.loads(storage.RUTA_DATOS.read_text(encoding="utf-8"))


# ---------- Alta ----------


def test_alta_empleado_correcta(client: TestClient) -> None:
    # CA-01
    respuesta = client.post(
        "/empleados",
        json={
            "nombre": "Ana López",
            "email": "ana@empresa.com",
            "cargo": "desarrollador",
        },
    )
    assert respuesta.status_code == 201
    assert respuesta.json() == {
        "id": 1,
        "nombre": "Ana López",
        "email": "ana@empresa.com",
        "cargo": "desarrollador",
        "activo": True,
    }


def test_alta_dos_empleados_ids_consecutivos(client: TestClient) -> None:
    # CA-02
    crear_empleado(client)
    assert crear_empleado(client, nombre="Luis")["id"] == 2


@pytest.mark.parametrize(
    "cambios",
    [{"email": "no-es-un-email"}, {"cargo": "director"}],
    ids=["email_invalido", "cargo_no_permitido"],
)
def test_alta_empleado_rechazada(client: TestClient, cambios: dict[str, str]) -> None:
    # CA-03 (y CA-04 para el cargo): 422 y no se guarda
    datos = {
        "nombre": "Ana López",
        "email": "ana@empresa.com",
        "cargo": "desarrollador",
    }
    datos.update(cambios)
    respuesta = client.post("/empleados", json=datos)
    assert respuesta.status_code == 422
    listado = client.get("/empleados")
    assert listado.status_code == 200
    assert listado.json() == []


def test_alta_cargo_con_mayusculas_rechazado(client: TestClient) -> None:
    # CA-04
    respuesta = client.post(
        "/empleados",
        json={"nombre": "Ana", "email": "ana@empresa.com", "cargo": "Manager"},
    )
    assert respuesta.status_code == 422
    assert client.get("/empleados").json() == []


@pytest.mark.parametrize("nombre", ["", "   ", "x" * 101])
def test_alta_nombre_invalido(client: TestClient, nombre: str) -> None:
    # CA-05, CA-06
    respuesta = client.post(
        "/empleados",
        json={"nombre": nombre, "email": "ana@empresa.com", "cargo": "soporte"},
    )
    assert respuesta.status_code == 422
    assert client.get("/empleados").json() == []


def test_alta_nombre_limite_100(client: TestClient) -> None:
    # CA-06
    assert crear_empleado(client, nombre="x" * 100)["nombre"] == "x" * 100


def test_alta_nombre_se_recorta(client: TestClient) -> None:
    # CA-06
    assert crear_empleado(client, nombre="  Ana  ")["nombre"] == "Ana"


@pytest.mark.parametrize("campo", ["nombre", "email", "cargo"])
def test_alta_campo_obligatorio_ausente(client: TestClient, campo: str) -> None:
    # CA-07
    datos = {"nombre": "Ana", "email": "ana@empresa.com", "cargo": "analista"}
    del datos[campo]
    assert client.post("/empleados", json=datos).status_code == 422
    assert client.get("/empleados").json() == []


def test_alta_ignora_id_y_activo(client: TestClient) -> None:
    # CA-08
    empleado = crear_empleado(client, id=99, activo=False)
    assert empleado["id"] == 1
    assert empleado["activo"] is True


def test_alta_email_repetido_permitido(client: TestClient) -> None:
    # CA-09
    primero = crear_empleado(client, email="mismo@empresa.com")
    segundo = crear_empleado(client, email="mismo@empresa.com")
    assert (primero["id"], segundo["id"]) == (1, 2)


@pytest.mark.parametrize("cargo", ["desarrollador", "analista", "manager", "soporte"])
def test_alta_acepta_los_cuatro_cargos(client: TestClient, cargo: str) -> None:
    # CA-10
    assert crear_empleado(client, cargo=cargo)["cargo"] == cargo


# ---------- Listado ----------


def test_listado_vacio(client: TestClient) -> None:
    # CA-11
    respuesta = client.get("/empleados")
    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listado_incluye_dados_de_baja_y_ordena_por_id(client: TestClient) -> None:
    # CA-12
    for _ in range(3):
        crear_empleado(client)
    assert client.delete("/empleados/2").status_code == 200
    respuesta = client.get("/empleados")
    assert respuesta.status_code == 200
    assert [e["id"] for e in respuesta.json()] == [1, 2, 3]


def test_listado_filtra_por_cargo_y_activo(client: TestClient) -> None:
    # CA-13 y CA-14
    crear_empleado(client, cargo="desarrollador")
    crear_empleado(client, cargo="analista")
    crear_empleado(client, cargo="analista")
    por_cargo = client.get("/empleados", params={"cargo": "analista"})
    assert por_cargo.status_code == 200
    assert [e["id"] for e in por_cargo.json()] == [2, 3]
    assert all(e["cargo"] == "analista" for e in por_cargo.json())

    assert client.delete("/empleados/2").status_code == 200
    inactivos = client.get("/empleados", params={"activo": "false"})
    assert inactivos.status_code == 200
    assert [e["id"] for e in inactivos.json()] == [2]
    activos = client.get("/empleados", params={"activo": "true"})
    assert activos.status_code == 200
    assert [e["id"] for e in activos.json()] == [1, 3]


def test_listado_filtros_combinados(client: TestClient) -> None:
    # CA-15
    crear_empleado(client, cargo="analista")
    crear_empleado(client, cargo="analista")
    crear_empleado(client, cargo="desarrollador")
    client.delete("/empleados/2")
    respuesta = client.get("/empleados", params={"cargo": "analista", "activo": "true"})
    assert respuesta.status_code == 200
    assert [e["id"] for e in respuesta.json()] == [1]


@pytest.mark.parametrize(
    "params",
    [{"cargo": "director"}, {"activo": "quizas"}],
    ids=["cargo_invalido", "activo_no_booleano"],
)
def test_listado_filtros_invalidos(client: TestClient, params: dict[str, str]) -> None:
    # CA-16
    assert client.get("/empleados", params=params).status_code == 422


# ---------- Detalle ----------


def test_detalle_empleado(client: TestClient) -> None:
    # CA-17
    creado = crear_empleado(client)
    respuesta = client.get("/empleados/1")
    assert respuesta.status_code == 200
    assert respuesta.json() == creado
    assert "contratos" not in respuesta.json()


@pytest.mark.parametrize("id_empleado", [999, 0, -1])
def test_detalle_inexistente(client: TestClient, id_empleado: int) -> None:
    # CA-18
    respuesta = client.get(f"/empleados/{id_empleado}")
    assert respuesta.status_code == 404
    assert respuesta.json() == NO_ENCONTRADO


def test_detalle_id_no_numerico(client: TestClient) -> None:
    # CA-19
    assert client.get("/empleados/abc").status_code == 422


# ---------- Actualización ----------

DATOS_NUEVOS = {
    "nombre": "Ana María",
    "email": "ana.maria@empresa.com",
    "cargo": "manager",
}


def test_actualizar_empleado(client: TestClient) -> None:
    # CA-20
    crear_empleado(client)
    respuesta = client.put("/empleados/1", json=DATOS_NUEVOS)
    esperado = {"id": 1, **DATOS_NUEVOS, "activo": True}
    assert respuesta.status_code == 200
    assert respuesta.json() == esperado
    assert client.get("/empleados/1").json() == esperado


def test_actualizar_empleado_de_baja_sigue_de_baja(client: TestClient) -> None:
    # CA-21
    crear_empleado(client)
    client.delete("/empleados/1")
    respuesta = client.put("/empleados/1", json=DATOS_NUEVOS)
    assert respuesta.status_code == 200
    assert respuesta.json() == {"id": 1, **DATOS_NUEVOS, "activo": False}


def test_actualizar_ignora_id_y_activo(client: TestClient) -> None:
    # CA-22
    crear_empleado(client)
    respuesta = client.put(
        "/empleados/1", json={**DATOS_NUEVOS, "id": 50, "activo": False}
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == 1
    assert respuesta.json()["activo"] is True


def test_actualizar_inexistente(client: TestClient) -> None:
    # CA-23
    respuesta = client.put("/empleados/999", json=DATOS_NUEVOS)
    assert respuesta.status_code == 404
    assert respuesta.json() == NO_ENCONTRADO


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"nombre": "Ana María", "email": "ana.maria@empresa.com"},
        {"nombre": "Ana María", "email": "no-es-un-email", "cargo": "manager"},
    ],
    ids=["sin_cargo", "email_invalido"],
)
def test_actualizar_invalido_no_cambia_datos(
    client: TestClient, cuerpo: dict[str, str]
) -> None:
    # CA-24
    original = crear_empleado(client)
    assert client.put("/empleados/1", json=cuerpo).status_code == 422
    assert client.get("/empleados/1").json() == original


# ---------- Baja lógica ----------


def test_baja_logica(client: TestClient) -> None:
    # CA-25
    crear_empleado(client)
    respuesta = client.delete("/empleados/1")
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is False
    assert client.get("/empleados/1").json()["activo"] is False


def test_baja_logica_idempotente(client: TestClient) -> None:
    # CA-26
    crear_empleado(client)
    client.delete("/empleados/1")
    respuesta = client.delete("/empleados/1")
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is False


def test_baja_inexistente(client: TestClient) -> None:
    # CA-27
    respuesta = client.delete("/empleados/999")
    assert respuesta.status_code == 404
    assert respuesta.json() == NO_ENCONTRADO


def test_baja_conserva_contratos(client: TestClient) -> None:
    # CA-28
    crear_empleado(client)
    contrato = crear_contrato(client, 1)
    assert client.delete("/empleados/1").status_code == 200
    respuesta = client.get("/empleados/1/contratos")
    assert respuesta.status_code == 200
    assert respuesta.json() == [contrato]


# ---------- Persistencia ----------


def test_persistencia_alta_empleado_y_contrato(client: TestClient) -> None:
    # CA-47
    empleado = crear_empleado(client)
    assert leer_fichero() == {"empleados": [empleado], "contratos": []}
    contrato = crear_contrato(client, 1, fecha_fin=None)
    assert contrato["fecha_fin"] is None
    assert leer_fichero() == {"empleados": [empleado], "contratos": [contrato]}


def test_persistencia_put_y_delete(client: TestClient) -> None:
    # CA-48
    crear_empleado(client)
    client.put("/empleados/1", json=DATOS_NUEVOS)
    assert leer_fichero()["empleados"] == [{"id": 1, **DATOS_NUEVOS, "activo": True}]
    client.delete("/empleados/1")
    assert leer_fichero()["empleados"] == [{"id": 1, **DATOS_NUEVOS, "activo": False}]


def test_persistencia_sobrevive_a_reinicio(client: TestClient) -> None:
    # CA-49
    crear_empleado(client)
    crear_empleado(client, nombre="Luis")
    contrato = crear_contrato(client, 1)
    with TestClient(app) as segundo:
        listado = segundo.get("/empleados")
        assert [e["id"] for e in listado.json()] == [1, 2]
        assert segundo.get("/empleados/1/contratos").json() == [contrato]
        assert crear_empleado(segundo, nombre="Eva")["id"] == 3


def test_fichero_inexistente_arranca_vacio_sin_crearlo(ruta_datos: Path) -> None:
    # CA-50
    with TestClient(app) as c:
        respuesta = c.get("/empleados")
        assert respuesta.status_code == 200
        assert respuesta.json() == []
    assert not ruta_datos.exists()


def test_fichero_corrupto_falla_al_arrancar(ruta_datos: Path) -> None:
    # CA-51
    ruta_datos.write_text("esto no es json", encoding="utf-8")
    with pytest.raises(ValueError, match="Fichero de datos corrupto"):
        with TestClient(app):
            pass
    assert ruta_datos.read_text(encoding="utf-8") == "esto no es json"


def test_ids_continuan_desde_el_maximo_cargado(ruta_datos: Path) -> None:
    # CA-52
    previo = {
        "empleados": [
            {
                "id": 1,
                "nombre": "Ana",
                "email": "ana@empresa.com",
                "cargo": "soporte",
                "activo": True,
            },
            {
                "id": 5,
                "nombre": "Luis",
                "email": "luis@empresa.com",
                "cargo": "manager",
                "activo": True,
            },
        ],
        "contratos": [
            {
                "id_contrato": 4,
                "id_empleado": 1,
                "fecha_inicio": "2024-01-01",
                "fecha_fin": None,
                "salario_anual": 30000.0,
                "tipo": "indefinido",
            }
        ],
    }
    ruta_datos.write_text(json.dumps(previo), encoding="utf-8")
    with TestClient(app) as client:
        assert crear_empleado(client)["id"] == 6
        assert crear_contrato(client, 1)["id_contrato"] == 5
