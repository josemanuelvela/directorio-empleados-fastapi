"""Tests de los endpoints de /empleados y de su persistencia."""

import json
from concurrent.futures import ThreadPoolExecutor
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


# ---------- Ronda 2: concurrencia, guardado atómico y valores no finitos ----------

CABECERA_JSON = {"Content-Type": "application/json"}
EMPLEADO_TEXTO = '{"nombre": "Ana", "email": "ana@empresa.com", "cargo": "analista"}'


def _rechaza_constante(constante: str) -> None:
    """Falla si la respuesta contiene NaN o infinitos (no es JSON estándar)."""
    raise AssertionError(f"JSON no estándar: {constante}")


def json_estandar(respuesta: Any) -> Any:
    """Parsea la respuesta rechazando NaN e infinitos."""
    return json.loads(respuesta.text, parse_constant=_rechaza_constante)


def enviar_texto(client: TestClient, metodo: str, url: str, texto: str) -> Any:
    """Envía un cuerpo JSON como texto (admite NaN e infinitos)."""
    return client.request(metodo, url, content=texto, headers=CABECERA_JSON)


def comprobar_422_estandar(respuesta: Any) -> list[dict[str, Any]]:
    """Comprueba 422, JSON estándar y errores con type, loc, msg e input."""
    assert respuesta.status_code == 422
    cuerpo = json_estandar(respuesta)
    errores = cuerpo["detail"]
    assert isinstance(errores, list)
    assert errores
    for error in errores:
        assert {"type", "loc", "msg", "input"} <= set(error)
    return errores


def leer_fichero_valido() -> dict[str, Any]:
    """Lee el fichero de datos y falla con una aserción si no es JSON válido."""
    try:
        return leer_fichero()
    except json.JSONDecodeError as error:
        raise AssertionError(
            f"El fichero de datos no es JSON válido: {error}"
        ) from error


def test_altas_concurrentes_ids_unicos(client: TestClient) -> None:
    # CA-53
    cuerpo = {"nombre": "Ana", "email": "ana@empresa.com", "cargo": "analista"}
    with ThreadPoolExecutor(max_workers=20) as pool:
        respuestas = list(
            pool.map(lambda _: client.post("/empleados", json=cuerpo), range(20))
        )
    assert [r.status_code for r in respuestas] == [201] * 20
    assert {r.json()["id"] for r in respuestas} == set(range(1, 21))
    listado = client.get("/empleados")
    assert listado.status_code == 200
    assert [e["id"] for e in listado.json()] == list(range(1, 21))
    assert len(leer_fichero_valido()["empleados"]) == 20


def test_guardar_se_llama_con_el_cerrojo_adquirido(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-55
    original = storage.guardar
    estados: list[bool] = []

    def espia() -> None:
        estados.append(hasattr(storage, "cerrojo") and storage.cerrojo.locked())
        original()

    monkeypatch.setattr(storage, "guardar", espia)
    contrato = {
        "fecha_inicio": "2024-01-01",
        "fecha_fin": "2024-12-31",
        "salario_anual": 30000.0,
        "tipo": "temporal",
    }
    datos = {"nombre": "Ana", "email": "ana@empresa.com", "cargo": "analista"}
    assert client.post("/empleados", json=datos).status_code == 201
    assert client.put("/empleados/1", json=datos).status_code == 200
    assert client.post("/empleados/1/contratos", json=contrato).status_code == 201
    assert client.delete("/empleados/1").status_code == 200
    assert estados == [True, True, True, True]
    assert hasattr(storage, "cerrojo")
    assert storage.cerrojo.locked() is False


def test_guardado_atomico_usa_temporal_y_os_replace(
    client: TestClient, ruta_datos: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-56
    assert hasattr(storage, "os")
    original = storage.os.replace
    llamadas: list[tuple[Path, Path]] = []

    def espia(origen: Any, destino: Any) -> None:
        llamadas.append((Path(origen), Path(destino)))
        original(origen, destino)

    monkeypatch.setattr(storage.os, "replace", espia)
    crear_empleado(client)
    assert len(llamadas) == 1
    origen, destino = llamadas[0]
    assert destino == ruta_datos
    assert origen != ruta_datos
    assert origen.parent == ruta_datos.parent
    assert [p.name for p in ruta_datos.parent.iterdir()] == ["empleados.json"]


def test_fallo_al_guardar_conserva_fichero_y_sin_temporales(
    client: TestClient, ruta_datos: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-57
    assert hasattr(storage, "os")
    crear_empleado(client)
    antes = ruta_datos.read_bytes()

    def falla(origen: Any, destino: Any) -> None:
        raise OSError("disco lleno")

    monkeypatch.setattr(storage.os, "replace", falla)
    with pytest.raises(OSError):
        client.post(
            "/empleados",
            json={"nombre": "Luis", "email": "luis@empresa.com", "cargo": "soporte"},
        )
    assert ruta_datos.read_bytes() == antes
    assert len(json.loads(antes)["empleados"]) == 1
    assert [p.name for p in ruta_datos.parent.iterdir()] == ["empleados.json"]


@pytest.mark.parametrize(
    "texto",
    [
        '{"nombre": NaN, "email": "ana@empresa.com", "cargo": "analista"}',
        '{"nombre": "Ana", "email": Infinity, "cargo": -Infinity}',
        '{"nombre": NaN}',
    ],
    ids=["nombre-nan", "email-y-cargo-infinitos", "faltan-campos"],
)
def test_alta_con_valores_no_finitos_da_422(
    client_sin_excepciones: TestClient, texto: str
) -> None:
    # CA-59
    respuesta = enviar_texto(client_sin_excepciones, "POST", "/empleados", texto)
    comprobar_422_estandar(respuesta)


def test_alta_nombre_nan_input_como_texto(client_sin_excepciones: TestClient) -> None:
    # CA-59
    texto = '{"nombre": NaN, "email": "ana@empresa.com", "cargo": "analista"}'
    respuesta = enviar_texto(client_sin_excepciones, "POST", "/empleados", texto)
    errores = comprobar_422_estandar(respuesta)
    error = next(e for e in errores if e["loc"] == ["body", "nombre"])
    assert error["input"] == "NaN"


def test_alta_faltan_campos_input_con_nan_como_texto(
    client_sin_excepciones: TestClient,
) -> None:
    # CA-59
    respuesta = enviar_texto(
        client_sin_excepciones, "POST", "/empleados", '{"nombre": NaN}'
    )
    errores = comprobar_422_estandar(respuesta)
    faltan = [e for e in errores if e["type"] == "missing"]
    assert {tuple(e["loc"]) for e in faltan} == {("body", "email"), ("body", "cargo")}
    assert all(e["input"] == {"nombre": "NaN"} for e in faltan)


def test_put_con_cargo_nan_da_422(client_sin_excepciones: TestClient) -> None:
    # CA-59
    crear_empleado(client_sin_excepciones)
    texto = '{"nombre": "Ana", "email": "ana@empresa.com", "cargo": NaN}'
    respuesta = enviar_texto(client_sin_excepciones, "PUT", "/empleados/1", texto)
    comprobar_422_estandar(respuesta)


@pytest.mark.parametrize("salario", ["NaN", "Infinity"])
def test_fichero_con_salario_no_finito_es_corrupto(
    ruta_datos: Path, salario: str
) -> None:
    # CA-60
    contenido = (
        '{"empleados": [{"id": 1, "nombre": "Ana", "email": "ana@empresa.com", '
        '"cargo": "analista", "activo": true}], "contratos": [{"id_contrato": 1, '
        '"id_empleado": 1, "fecha_inicio": "2024-01-01", "fecha_fin": null, '
        f'"salario_anual": {salario}, "tipo": "temporal"}}]}}'
    )
    ruta_datos.write_text(contenido, encoding="utf-8")
    with pytest.raises(ValueError):
        with TestClient(app):
            pass
    assert ruta_datos.read_text(encoding="utf-8") == contenido


# ---------- Ronda 3: reintento del guardado ante PermissionError (D34) ----------

EMPLEADO_NUEVO = {"nombre": "Luis", "email": "luis@empresa.com", "cargo": "soporte"}


def sustituir_pausa_y_replace(
    monkeypatch: pytest.MonkeyPatch,
    fallos: int | None,
    error: OSError,
) -> tuple[list[tuple[Path, Path]], list[float]]:
    """Sustituye storage.pausa y storage.os.replace; devuelve (llamadas, pausas).

    El sustituto de os.replace lanza `error` en las `fallos` primeras llamadas
    (siempre si `fallos` es None) y después llama al os.replace original.
    """
    assert hasattr(storage, "pausa")
    assert hasattr(storage, "os")
    original = storage.os.replace
    llamadas: list[tuple[Path, Path]] = []
    pausas: list[float] = []

    def sustituto(origen: Any, destino: Any) -> None:
        llamadas.append((Path(origen), Path(destino)))
        if fallos is None or len(llamadas) <= fallos:
            raise error
        original(origen, destino)

    monkeypatch.setattr(storage, "pausa", pausas.append)
    monkeypatch.setattr(storage.os, "replace", sustituto)
    return llamadas, pausas


def comprobar_solo_fichero_de_datos(ruta_datos: Path) -> None:
    """Comprueba que la carpeta de datos solo contiene empleados.json."""
    assert [p.name for p in ruta_datos.parent.iterdir()] == ["empleados.json"]


def test_reintento_fallo_transitorio(
    client: TestClient, ruta_datos: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-63
    llamadas, pausas = sustituir_pausa_y_replace(
        monkeypatch, 2, PermissionError("bloqueado")
    )
    respuesta = client.post("/empleados", json=EMPLEADO_NUEVO)
    assert respuesta.status_code == 201
    assert len(llamadas) == 3
    assert len({origen for origen, _ in llamadas}) == 1
    origen, _ = llamadas[0]
    assert origen != ruta_datos
    assert origen.parent == ruta_datos.parent
    assert all(destino == ruta_datos for _, destino in llamadas)
    assert pausas == pytest.approx([0.05, 0.10])
    assert leer_fichero_valido() == {
        "empleados": [respuesta.json()],
        "contratos": [],
    }
    comprobar_solo_fichero_de_datos(ruta_datos)


def test_reintento_exito_en_el_ultimo_intento(
    client: TestClient, ruta_datos: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-64
    llamadas, pausas = sustituir_pausa_y_replace(
        monkeypatch, 4, PermissionError("bloqueado")
    )
    respuesta = client.post("/empleados", json=EMPLEADO_NUEVO)
    assert respuesta.status_code == 201
    assert len(llamadas) == 5
    assert pausas == pytest.approx([0.05, 0.10, 0.15, 0.20])
    assert pausas == sorted(set(pausas))
    assert leer_fichero_valido()["empleados"] == [respuesta.json()]
    comprobar_solo_fichero_de_datos(ruta_datos)


def test_reintento_fallo_persistente_propaga_permission_error(
    client: TestClient, ruta_datos: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-65
    crear_empleado(client)
    antes = ruta_datos.read_bytes()
    llamadas, pausas = sustituir_pausa_y_replace(
        monkeypatch, None, PermissionError("bloqueado")
    )
    with pytest.raises(PermissionError):
        client.post("/empleados", json=EMPLEADO_NUEVO)
    assert len(llamadas) == 5
    assert pausas == pytest.approx([0.05, 0.10, 0.15, 0.20])
    assert ruta_datos.read_bytes() == antes
    comprobar_solo_fichero_de_datos(ruta_datos)


def test_reintento_fallo_persistente_responde_500(
    client_sin_excepciones: TestClient,
    ruta_datos: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # CA-66
    crear_empleado(client_sin_excepciones)
    antes = ruta_datos.read_bytes()
    llamadas, pausas = sustituir_pausa_y_replace(
        monkeypatch, None, PermissionError("bloqueado")
    )
    respuesta = client_sin_excepciones.post("/empleados", json=EMPLEADO_NUEVO)
    assert respuesta.status_code == 500
    assert len(llamadas) == 5
    assert pausas == pytest.approx([0.05, 0.10, 0.15, 0.20])
    assert ruta_datos.read_bytes() == antes
    comprobar_solo_fichero_de_datos(ruta_datos)


def test_otro_oserror_no_se_reintenta(
    client: TestClient, ruta_datos: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-67
    crear_empleado(client)
    antes = ruta_datos.read_bytes()
    llamadas, pausas = sustituir_pausa_y_replace(
        monkeypatch, None, OSError("disco lleno")
    )
    with pytest.raises(OSError) as info:
        client.post("/empleados", json=EMPLEADO_NUEVO)
    assert not isinstance(info.value, PermissionError)
    assert len(llamadas) == 1
    assert pausas == []
    assert ruta_datos.read_bytes() == antes
    comprobar_solo_fichero_de_datos(ruta_datos)


# ---------- Ronda 4: sustitutos Unicode sueltos en la entrada (D35) ----------

SUSTITUTO = r"\ud800"
CONTRATO_CON_TIPO = (
    rb'{"fecha_inicio": "2024-01-01", "fecha_fin": "2024-12-31", '
    rb'"salario_anual": 30000.0, "tipo": "%s"}'
)
CONTRATO_CON_FECHA = (
    rb'{"fecha_inicio": "%s", "fecha_fin": "2024-12-31", '
    rb'"salario_anual": 30000.0, "tipo": "temporal"}'
)


def enviar_bytes(client: TestClient, metodo: str, url: str, cuerpo: bytes) -> Any:
    """Envía un cuerpo JSON como bytes con el escape literal del sustituto."""
    return client.request(metodo, url, content=cuerpo, headers=CABECERA_JSON)


def empleado_bytes(nombre: str, email: str, cargo: str) -> bytes:
    """Construye el cuerpo de un empleado con valores ya escapados en JSON."""
    texto = f'{{"nombre": "{nombre}", "email": "{email}", "cargo": "{cargo}"}}'
    return texto.encode("utf-8")


def comprobar_error_de_campo(respuesta: Any, campo: str, entrada: str) -> None:
    """Comprueba 422 estándar con un error en `body.<campo>` y su input en texto."""
    errores = comprobar_422_estandar(respuesta)
    inputs = [e["input"] for e in errores if e["loc"] == ["body", campo]]
    assert inputs == [entrada]


def comprobar_sin_datos(client: TestClient, ruta_datos: Path) -> None:
    """Comprueba que no hay empleados y que el fichero de datos no existe."""
    listado = client.get("/empleados")
    assert listado.status_code == 200
    assert listado.json() == []
    assert not ruta_datos.exists()


@pytest.mark.parametrize(
    ("nombre", "esperado"),
    [(SUSTITUTO, SUSTITUTO), (f"Ana{SUSTITUTO}", f"Ana{SUSTITUTO}")],
)
def test_alta_nombre_con_sustituto_suelto(
    client_sin_excepciones: TestClient,
    ruta_datos: Path,
    nombre: str,
    esperado: str,
) -> None:
    # CA-68
    cuerpo = empleado_bytes(nombre, "ana@empresa.com", "analista")
    respuesta = enviar_bytes(client_sin_excepciones, "POST", "/empleados", cuerpo)
    comprobar_error_de_campo(respuesta, "nombre", esperado)
    comprobar_sin_datos(client_sin_excepciones, ruta_datos)


def test_alta_nombre_con_par_de_sustitutos_valido(
    client_sin_excepciones: TestClient,
) -> None:
    # CA-68 (control: un par válido no es un sustituto suelto)
    cuerpo = empleado_bytes(r"Ana 😀", "ana@empresa.com", "analista")
    respuesta = enviar_bytes(client_sin_excepciones, "POST", "/empleados", cuerpo)
    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Ana \U0001f600"


def test_alta_email_con_sustituto_suelto(
    client_sin_excepciones: TestClient, ruta_datos: Path
) -> None:
    # CA-69
    cuerpo = empleado_bytes("Ana", f"ana{SUSTITUTO}@empresa.com", "analista")
    respuesta = enviar_bytes(client_sin_excepciones, "POST", "/empleados", cuerpo)
    comprobar_error_de_campo(respuesta, "email", f"ana{SUSTITUTO}@empresa.com")
    comprobar_sin_datos(client_sin_excepciones, ruta_datos)


def test_alta_cargo_con_sustituto_suelto(
    client_sin_excepciones: TestClient, ruta_datos: Path
) -> None:
    # CA-70
    cuerpo = empleado_bytes("Ana", "ana@empresa.com", SUSTITUTO)
    respuesta = enviar_bytes(client_sin_excepciones, "POST", "/empleados", cuerpo)
    comprobar_error_de_campo(respuesta, "cargo", SUSTITUTO)
    comprobar_sin_datos(client_sin_excepciones, ruta_datos)


@pytest.mark.parametrize(
    ("cuerpo", "campo"),
    [
        (empleado_bytes("Ana María", "ana.maria@empresa.com", SUSTITUTO), "cargo"),
        (empleado_bytes(SUSTITUTO, "ana.maria@empresa.com", "manager"), "nombre"),
    ],
)
def test_put_con_sustituto_suelto(
    client_sin_excepciones: TestClient,
    ruta_datos: Path,
    cuerpo: bytes,
    campo: str,
) -> None:
    # CA-71
    original = crear_empleado(client_sin_excepciones)
    antes = ruta_datos.read_bytes()
    respuesta = enviar_bytes(client_sin_excepciones, "PUT", "/empleados/1", cuerpo)
    comprobar_error_de_campo(respuesta, campo, SUSTITUTO)
    detalle = client_sin_excepciones.get("/empleados/1")
    assert detalle.status_code == 200
    assert detalle.json() == original
    assert ruta_datos.read_bytes() == antes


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
