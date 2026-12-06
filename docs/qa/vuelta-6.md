# Informe QA — Directorio de empleados y contratos (vuelta 6, ronda D35 / T-18)

**Veredicto global:** OK con warnings
**Resumen:** 14 OK · 0 KO · 3 WARNING

Es una auditoría de solo lectura: no modifiqué nada. `git status` está limpio tras ejecutar todo. `app/db/` no existe, así que los tests no crearon `empleados.json`.

## 1. Herramientas ejecutadas

| Herramienta | Comando | Resultado |
|---|---|---|
| Python | `uv run --no-sync python --version` | 3.13.18, `.venv` presente. OK |
| pytest | `uv run --no-sync python -B -m pytest -v -p no:cacheprovider` | 108 passed, 0 failed (1,11 s). OK |
| mypy | `uv run --no-sync python -B -m mypy --cache-dir=nul app` | Success: no issues found in 7 source files. OK |
| Ruff lint | `uv run --no-sync ruff check --no-fix --no-cache .` | All checks passed. OK |
| Ruff format | `uv run --no-sync ruff format --check --diff --no-cache .` | 24 files already formatted. OK |
| git | `git status`, `git diff 405ec3f~1 de269eb --stat` | Árbol limpio. La ronda toca solo `app/main.py` (+9/−2) y `tests/test_empleados.py` (+163). `pyproject.toml` no ha cambiado. OK |

## 2. Rúbrica

| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1. Modelo Empleado | CA-01, 03, 04 a 10, 24, 59, 68 a 71, 73 | `test_alta_*`, `test_actualizar_invalido_no_cambia_datos`, `test_alta_con_valores_no_finitos_da_422`, `test_alta_nombre_con_sustituto_suelto`, `test_alta_email_con_sustituto_suelto`, `test_alta_cargo_con_sustituto_suelto`, `test_put_con_sustituto_suelto`. Todos pasan. | OK |
| 2. Modelo Contrato y relación | CA-29 a 40, 58, 59, 72, 73 | `test_contratos.py` y `test_alta_contrato_con_tipo_sustituto_suelto` y `test_alta_contrato_con_fecha_sustituto_suelto` (en `test_empleados.py`). Todos pasan. | OK |
| 3. CRUD de empleados | CA-01 a 28, 53, 68, 71 | Cubiertos y en verde. | OK |
| 4. Endpoints de contratos | CA-29, 36 a 46, 54, 61, 62, 72 | Cubiertos y en verde. | OK |
| 5. Pruebas pytest obligatorias | CA-01, 03, 13, 29 | Las 4 existen con los nombres que fija `.claude/agents/tester.md` y pasan. Son `test_alta_empleado_correcta`, `test_alta_empleado_rechazada[email_invalido]` y `[cargo_no_permitido]`, `test_listado_filtra_por_cargo_y_activo` y `test_registrar_contrato_empleado_existente`. | OK |

## 3. Spec ↔ código ↔ tests

Esta tabla cubre la ronda D35. El resto de los CA, del 01 al 67, siguen cubiertos y en verde en la suite de 108 tests, sin regresiones.

| CA | Requisito (resumen) | Implementación | Test | Veredicto | Destino | Detalle |
|---|---|---|---|---|---|---|
| CA-68 | `nombre` con `\ud800` o `Ana\ud800` da 422, `loc` `["body","nombre"]`, `input` en texto, sin guardar nada. El control con `Ana 😀` da 201. | `app/main.py:35-36` (backslashreplace). Pydantic ya rechaza el valor en el modelo. | `test_alta_nombre_con_sustituto_suelto[...]` (2 casos) y `test_alta_nombre_con_par_de_sustitutos_valido` (`tests/test_empleados.py:797-821`) | OK (con WARNING W1) | tester | Ver W1. |
| CA-69 | `email` con sustituto da 422, `loc` `["body","email"]`, `input` en texto. | `app/main.py:35-36` | `test_alta_email_con_sustituto_suelto` (`:824`) | OK | — | — |
| CA-70 | `cargo` con sustituto da 422, `loc` `["body","cargo"]`. | `app/main.py:35-36` | `test_alta_cargo_con_sustituto_suelto` (`:834`) | OK | — | — |
| CA-71 | `PUT` con sustituto en `cargo` o `nombre` da 422. `GET` devuelve los datos originales y el fichero queda byte a byte igual. | `app/main.py` | `test_put_con_sustituto_suelto` (`:844-865`) | OK | — | — |
| CA-72 | `tipo` con sustituto da 422. `GET` de contratos devuelve `[]` y el fichero no cambia. | `app/main.py` | `test_alta_contrato_con_tipo_sustituto_suelto` (`:868`) | OK | — | — |
| CA-73 | Sustituto en `fecha_inicio`, y en una clave del objeto (`input` con primera clave `\ud800` en texto). El fichero no cambia y `GET /empleados` devuelve solo el empleado 1. | `app/main.py:37-41` sustituye también las claves. | `test_alta_contrato_con_fecha_sustituto_suelto` (`:885`) y `test_alta_con_clave_sustituto_suelto_en_el_input` (`:904`) | OK | — | — |
| CA-58, CA-59 | Siguen en verde. La sustitución de no finitos se conserva en `app/main.py:31-34`. | Sí | `test_salario_no_finito_da_422` y los tests de valores no finitos | OK | — | — |
| T-18 | Solo se toca `app/main.py`. Los modelos no cambian (N-22). Mypy y Ruff limpios. `pyproject.toml` no ha cambiado. | Sí | — | OK | — | — |
| N-21 a N-25 | N-21: `backslashreplace`, aplicado en `app/main.py:36`. N-22: sin validación nueva en el modelo (`app/models.py:34-38` intacto). N-23: se sustituyen las claves (`app/main.py:39`). N-24: sin CA nuevos. N-25: control del par válido presente. | Sí | Cubiertos por los tests anteriores | OK | — | — |

## 4. Reglas del proyecto, calidad técnica y estilo

- **OK** · `AGENTS.md` «Código»: tipos completos y `response_model` en todos los endpoints. Las altas usan `status_code=201`. Los 404 y 409 usan `HTTPException` con el mensaje exacto de la spec. Los modelos de entrada y salida están separados. Hay docstrings en todo. No hay `# type: ignore`, `# noqa`, `except:` sin tipo ni `request.json()`. `app/storage.py:68` usa `except BaseException`, que sí lleva tipo.
- **OK** · Persistencia: `RUTA_DATOS` se calcula con `Path(__file__)` (`app/storage.py:14`). `cargar()` va en el lifespan. `guardar()` se llama tras cada cambio, dentro de `storage.cerrojo`. La fixture `autouse` de `tests/conftest.py:13-18` usa un fichero temporal. Ejecutar los tests no creó `app/db/empleados.json`.
- **OK** · Pydantic v2: no hay `.dict()`, `class Config` ni `@validator`. Todo es sincrónico, sin bloqueos dentro de `async def`; solo el lifespan y el manejador son `async`, y no bloquean. Los tests están aislados: cada uno usa su propio `tmp_path`. Los identificadores van en español sin tildes ni ñ.
- **OK** · `date.today()` solo aparece dentro de `hoy()` (`app/routers/contratos.py:16`), como pide la spec §6.15.
- **WARNING W1** · `tests/test_empleados.py:814-821` · destino **tester** · El control del par de sustitutos válido (`CA-68`) envía el emoji como carácter literal UTF-8 (`r"Ana 😀"`), no como el escape JSON `\ud83d\ude00` que describe la spec (§6.14 y N-25: «el JSON lo convierte en un carácter normal»). Pasa, pero no ejercita el camino del par escapado. Para ser estricto debería enviarse como bytes con `\ud83d\ude00`.
- **WARNING W2** · `tests/test_empleados.py:444-463` · destino **tester** · `json_estandar` y `comprobar_422_estandar` no comprueban lo que exige la spec §7 en «Respuesta JSON estándar». Falta recorrer recursivamente valores y claves de `datos` comprobando que todas las cadenas se pueden codificar con `.encode("utf-8")`. Hoy solo detecta el reenvío del escape en los `input` que se comparan de forma explícita. Un sustituto residual en `msg` o `ctx` pasaría desapercibido.
- **WARNING W3** · `app/main.py:29` y `app/main.py:51` · destino **desarrollador** (menor, PEP 257) · La docstring del manejador, «con los valores no finitos pasados a texto», quedó desactualizada: ahora también sustituye las cadenas no codificables. El nombre `sustituir_no_finitos` tampoco refleja ya su doble función, aunque su docstring sí está actualizada. Cambiar el nombre es opcional, porque la spec no lo fija. No hay conflicto con Ruff.
- No hay spec ambigua ni contradicciones nuevas. Las dudas N-21 a N-25 están resueltas y aplicadas. Tampoco hay funcionalidad no pedida: los endpoints son exactamente los siete de §5.

## 5. Recomendaciones por destino

**Arquitecto:** ninguna.

**Humano:** ninguna. No hay contradicciones entre `AGENTS.md` y Ruff.

**Tester** (no bloquean):
1. W1: que el control del par válido envíe el escape `\ud83d\ude00` como bytes JSON.
2. W2: añadir en `comprobar_422_estandar` el recorrido recursivo que exige §7. Debe comprobar que todas las cadenas, valores y claves, se codifican en UTF-8.

**Desarrollador** (no bloquea):
1. W3: actualizar la docstring del manejador, y opcionalmente renombrar `sustituir_no_finitos`.

Ningún hallazgo es KO, así que la ronda puede cerrarse. Los WARNING los revisa el humano al final.

Ficheros relevantes:
- `C:\pp\Actividad1Bis\app\main.py`
- `C:\pp\Actividad1Bis\tests\test_empleados.py`
- `C:\pp\Actividad1Bis\docs\spec.md`
- `C:\pp\Actividad1Bis\docs\tareas.md`
