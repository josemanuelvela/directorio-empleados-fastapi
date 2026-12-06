"""Tests de los endpoints de /empleados/{id}/contratos."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.routers import contratos as rutas_contratos
from tests.test_empleados import (
    SUSTITUTO,
    comprobar_422_estandar,
    comprobar_error_de_campo,
    crear_contrato,
    crear_empleado,
    enviar_bytes,
    enviar_texto,
    leer_fichero_valido,
)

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


# ---------- Ronda 2: concurrencia, valores no finitos y frontera de vencido ----------


def test_contratos_concurrentes_ids_unicos(client: TestClient) -> None:
    # CA-54
    crear_empleado(client)
    with ThreadPoolExecutor(max_workers=20) as pool:
        respuestas = list(
            pool.map(
                lambda _: client.post("/empleados/1/contratos", json=CONTRATO_VALIDO),
                range(20),
            )
        )
    assert [r.status_code for r in respuestas] == [201] * 20
    assert {r.json()["id_contrato"] for r in respuestas} == set(range(1, 21))
    assert len(contratos_del_empleado(client, 1)) == 20
    assert len(leer_fichero_valido()["contratos"]) == 20


def contrato_texto(**cambios: str) -> str:
    """Contrato válido como texto JSON; cada valor sustituido va tal cual."""
    campos = {
        "fecha_inicio": '"2024-01-01"',
        "fecha_fin": '"2024-12-31"',
        "salario_anual": "30000.0",
        "tipo": '"temporal"',
    }
    campos.update(cambios)
    return "{" + ", ".join(f'"{k}": {v}' for k, v in campos.items()) + "}"


@pytest.mark.parametrize(
    ("salario", "entrada"),
    [
        ("NaN", "NaN"),
        ("Infinity", "Infinity"),
        ("-Infinity", "-Infinity"),
        ("1e999", "Infinity"),
    ],
)
def test_salario_no_finito_da_422(
    client_sin_excepciones: TestClient, salario: str, entrada: str
) -> None:
    # CA-58
    client = client_sin_excepciones
    crear_empleado(client)
    respuesta = enviar_texto(
        client,
        "POST",
        "/empleados/1/contratos",
        contrato_texto(salario_anual=salario),
    )
    errores = comprobar_422_estandar(respuesta)
    assert len(errores) == 1
    assert errores[0]["loc"] == ["body", "salario_anual"]
    assert errores[0]["input"] == entrada
    assert contratos_del_empleado(client, 1) == []


@pytest.mark.parametrize(
    "cambio",
    [
        {"fecha_inicio": "NaN"},
        {"fecha_fin": "Infinity"},
        {"tipo": "-Infinity"},
    ],
    ids=["fecha_inicio", "fecha_fin", "tipo"],
)
def test_contrato_con_valores_no_finitos_da_422(
    client_sin_excepciones: TestClient, cambio: dict[str, str]
) -> None:
    # CA-59
    crear_empleado(client_sin_excepciones)
    respuesta = enviar_texto(
        client_sin_excepciones,
        "POST",
        "/empleados/1/contratos",
        contrato_texto(**cambio),
    )
    comprobar_422_estandar(respuesta)


def fijar_hoy(monkeypatch: pytest.MonkeyPatch, dia: date) -> None:
    """Sustituye hoy() del router de contratos por un día fijo."""
    assert hasattr(rutas_contratos, "hoy")
    monkeypatch.setattr(rutas_contratos, "hoy", lambda: dia)


def preparar_frontera(client: TestClient) -> None:
    """Empleado 1 con los contratos A, B, C y D de la frontera de vencido."""
    crear_empleado(client)
    for fin in ("2030-06-15", "2030-06-14", "2030-06-16", None):
        crear_contrato(client, 1, fecha_inicio="2030-01-01", fecha_fin=fin)


def ids_contratos(client: TestClient, **params: str) -> list[int]:
    """Ids de contrato del listado del empleado 1 con los parámetros dados."""
    respuesta = client.get("/empleados/1/contratos", params=params)
    assert respuesta.status_code == 200
    return [c["id_contrato"] for c in respuesta.json()]


def test_frontera_vencido_termina_hoy_es_vigente(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-61
    fijar_hoy(monkeypatch, date(2030, 6, 15))
    preparar_frontera(client)
    assert ids_contratos(client, vencidos="true") == [2]
    assert ids_contratos(client, vencidos="false") == [1, 3, 4]
    assert ids_contratos(client) == [1, 2, 3, 4]


def test_frontera_vencido_dos_dias_despues(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-62
    fijar_hoy(monkeypatch, date(2030, 6, 17))
    preparar_frontera(client)
    assert ids_contratos(client, vencidos="true") == [1, 2, 3]
    assert ids_contratos(client, vencidos="false") == [4]


# ---------- Ronda 4: sustitutos Unicode sueltos en la entrada (D35) ----------

CONTRATO_CON_TIPO = (
    rb'{"fecha_inicio": "2024-01-01", "fecha_fin": "2024-12-31", '
    rb'"salario_anual": 30000.0, "tipo": "%s"}'
)
CONTRATO_CON_FECHA = (
    rb'{"fecha_inicio": "%s", "fecha_fin": "2024-12-31", '
    rb'"salario_anual": 30000.0, "tipo": "temporal"}'
)


def test_alta_contrato_con_tipo_sustituto_suelto(
    client_sin_excepciones: TestClient, ruta_datos: Path
) -> None:
    # CA-72
    crear_empleado(client_sin_excepciones)
    antes = ruta_datos.read_bytes()
    cuerpo = CONTRATO_CON_TIPO % SUSTITUTO.encode("ascii")
    respuesta = enviar_bytes(
        client_sin_excepciones, "POST", "/empleados/1/contratos", cuerpo
    )
    comprobar_error_de_campo(respuesta, "tipo", SUSTITUTO)
    contratos = client_sin_excepciones.get("/empleados/1/contratos")
    assert contratos.status_code == 200
    assert contratos.json() == []
    assert ruta_datos.read_bytes() == antes


def test_alta_contrato_con_fecha_sustituto_suelto(
    client_sin_excepciones: TestClient, ruta_datos: Path
) -> None:
    # CA-73 (fecha)
    crear_empleado(client_sin_excepciones)
    antes = ruta_datos.read_bytes()
    cuerpo = CONTRATO_CON_FECHA % SUSTITUTO.encode("ascii")
    respuesta = enviar_bytes(
        client_sin_excepciones, "POST", "/empleados/1/contratos", cuerpo
    )
    comprobar_error_de_campo(respuesta, "fecha_inicio", SUSTITUTO)
    contratos = client_sin_excepciones.get("/empleados/1/contratos")
    assert contratos.status_code == 200
    assert contratos.json() == []
    assert ruta_datos.read_bytes() == antes
    listado = client_sin_excepciones.get("/empleados")
    assert [e["id"] for e in listado.json()] == [1]


def test_alta_con_clave_sustituto_suelto_en_el_input(
    client_sin_excepciones: TestClient, ruta_datos: Path
) -> None:
    # CA-73 (claves)
    crear_empleado(client_sin_excepciones)
    antes = ruta_datos.read_bytes()
    cuerpo = rb'{"\ud800": "x", "nombre": "Ana"}'
    respuesta = enviar_bytes(client_sin_excepciones, "POST", "/empleados", cuerpo)
    errores = comprobar_422_estandar(respuesta)
    inputs = [e["input"] for e in errores if e["loc"] == ["body", "email"]]
    assert inputs == [{SUSTITUTO: "x", "nombre": "Ana"}]
    assert list(inputs[0])[0] == SUSTITUTO
    assert ruta_datos.read_bytes() == antes
    listado = client_sin_excepciones.get("/empleados")
    assert [e["id"] for e in listado.json()] == [1]
