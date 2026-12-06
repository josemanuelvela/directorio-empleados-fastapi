# Informe QA — Directorio de empleados y contratos (vuelta 7)

**Veredicto global:** OK con warnings
**Resumen:** 14 OK · 0 KO · 2 WARNING

Los CA-01 a CA-73 tienen implementación y test, y todos pasan. Los 3 cambios de la vuelta 6 (W1, W2, W3) están bien aplicados. No encuentro regresiones.

## 1. Herramientas ejecutadas
| Herramienta | Comando | Resultado |
|---|---|---|
| Entorno | `uv run --no-sync python --version` | Python 3.13.18. El `.venv` existe. `os.name` es `nt`. |
| pytest | `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` | 108 passed |
| mypy | `uv run --no-sync python -B -m mypy --cache-dir=nul app` | Sin errores en 7 ficheros |
| Ruff lint | `uv run --no-sync ruff check --no-fix --no-cache .` | All checks passed |
| Ruff formato | `uv run --no-sync ruff format --check --diff --no-cache .` | 25 ficheros ya formateados |
| git | `git status --short`, `ls app/db`, `git diff HEAD~2 --stat -- app pyproject.toml` | El árbol queda limpio. `app/db` no existe, así que los tests no escriben el fichero real. `pyproject.toml` no cambia. Solo `app/main.py` cambia en `app/`. |

Ejecuté también las 4 pruebas obligatorias por separado, con `-k`: 5 passed. Son 5 porque `test_alta_empleado_rechazada` está parametrizado.

## 2. Rúbrica
| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1. Modelo Empleado | CA-01, 03 a 10, 24, 59, 68 a 71, 73 | `tests/test_empleados.py` | OK |
| 2. Modelo Contrato y relación | CA-29 a 40, 58, 59, 72, 73 | `tests/test_contratos.py` | OK |
| 3. CRUD de empleados | CA-01, 02, 11 a 28, 53, 68, 71 | `tests/test_empleados.py` | OK |
| 4. Endpoints de contratos | CA-29, 36, 37, 40 a 46, 54, 61, 62, 72 | `tests/test_contratos.py` | OK |
| 5. Pruebas obligatorias | CA-01, CA-03, CA-13, CA-29 | `test_alta_empleado_correcta` (`test_empleados.py:54`), `test_alta_empleado_rechazada` (`:85`), `test_listado_filtra_por_cargo_y_activo` (`:180`), `test_registrar_contrato_empleado_existente` (`test_contratos.py:44`). Los 4 nombres coinciden con `.claude/agents/tester.md:56-59` y pasan. | OK |

## 3. Spec ↔ código ↔ tests

Cada fila agrupa los CA que cubre el mismo conjunto de tests.

| CA | Requisito (resumen) | Implementación | Test | Veredicto | Destino | Detalle |
|---|---|---|---|---|---|---|
| CA-01 a CA-52 | Funcionalidad base y persistencia | `app/routers/*.py`, `app/models.py`, `app/storage.py` | `tests/test_empleados.py`, `tests/test_contratos.py` | OK | — | Sin cambios en esta vuelta. Los tests pasan. |
| CA-53 a CA-57 | Concurrencia y guardado atómico | `storage.cerrojo` y `with storage.cerrojo:` en las 4 escrituras. `guardar()` usa un temporal en la misma carpeta y `os.replace`. | `test_empleados.py:490-585`, `test_contratos.py:252` | OK | — | |
| CA-58, CA-59, CA-60 | Valores no finitos | `salario_anual` con `Field(gt=0, allow_inf_nan=False)` en `app/models.py:54`. `sustituir_no_representables` en `app/main.py:29`. | `test_contratos.py:280-328`, `test_empleados.py:586-640` | OK | — | CA-58 comprueba `loc`, `input` y el listado posterior. `1e999` da `"Infinity"`. |
| CA-61, CA-62 | Frontera de vencido con `hoy()` | `hoy()` en `app/routers/contratos.py:13`, llamada en cada petición | `test_contratos.py:351-370` | OK | — | |
| CA-63 a CA-67 | Reintento ante `PermissionError` | `INTENTOS_REEMPLAZO=5`, `pausa()`, bucle en `guardar()` | `test_empleados.py:679-770` | OK | — | Pausas `0.05*n`, sin pausa tras el último intento. Otro `OSError` no se reintenta. |
| CA-68 | Sustituto en `nombre`, más el control del par válido | Rechazo propio de Pydantic y manejador del 422 | `test_empleados.py:803-827` | OK | — | W1 corregido: el control envía `\ud83d\ude00` como bytes JSON (`:824`) y espera `"Ana 😀"`. |
| CA-69, CA-70 | Sustituto en `email` y en `cargo` | Igual | `test_empleados.py:830-847` | OK | — | |
| CA-71 | `PUT` con sustituto, sin cambios | Igual | `test_empleados.py:850-871` | OK | — | Comprueba el `GET` y el contenido del fichero byte a byte. |
| CA-72 | Sustituto en `tipo` de un contrato | Igual | `test_contratos.py:384` | OK | — | Movido a `test_contratos.py`, con las mismas aserciones. |
| CA-73 | Sustituto en `fecha_inicio` y en una clave del objeto | `sustituir_no_representables` recorre valores y claves (`app/main.py:37-41`) con `encode("utf-8", "backslashreplace")` | `test_contratos.py:401` y `:420` | OK | — | Movido sin cambiar lo que comprueba. Ver W-B. |

Comprobaciones adicionales:
- **W2 (§7).** `comprobar_cadenas_utf8` (`test_empleados.py:454`) recorre valores y claves de forma recursiva. `comprobar_422_estandar` la llama (`:471`), así que todos los tests de 422 estándar la aplican. Cumple §7.
- **W3.** La función se llama ahora `sustituir_no_representables`. Su docstring (`app/main.py:30`) y el del manejador (`:51`) coinciden con el comportamiento. No queda ninguna referencia al nombre antiguo.
- **T-18.** Solo cambia `app/main.py`. Los modelos y `pyproject.toml` quedan intactos. mypy y Ruff pasan.
- **Tareas.** Las tareas T-01 a T-18 están implementadas.
- **Endpoints.** Hay exactamente 7, sin extras.

## 4. Reglas del proyecto, calidad técnica y estilo
- OK · `AGENTS.md`. No hay `# type: ignore`, `# noqa`, `except:` sin tipo, `request.json()`, `.dict()`, `class Config` ni `@validator` en `app` ni en `tests`. Los modelos de entrada y salida están separados. Los endpoints declaran `response_model` y las altas usan `status_code=201`. Los 404 y 409 usan los mensajes de la spec. Hay docstring en cada módulo, endpoint y función pública, y los tipos están completos.
- OK · Persistencia (`app/storage.py:14`). `RUTA_DATOS` se calcula con `Path(__file__)`. `cargar()` se ejecuta en el lifespan y `guardar()` se llama tras cada cambio. La fixture `autouse` `ruta_datos` (`tests/conftest.py:13`) usa un fichero temporal.
- OK · Pydantic v2 (`model_dump`, `model_validate`, `model_validator`). Los endpoints son `def` síncronos, sin llamadas bloqueantes dentro de `async def`. El único `async def` real es el manejador del 422, que no bloquea.
- OK · Los tests están aislados: cada uno usa su propio `tmp_path` y su propio cliente.
- OK · Los identificadores están en español, sin tildes ni ñ.
- WARNING · `tests/test_contratos.py:14-24` · destino tester. Importa helpers (`SUSTITUTO`, `enviar_bytes`, `comprobar_422_estandar`, `leer_fichero_valido`, entre otros) desde `tests/test_empleados.py`. Eso acopla los dos ficheros de test. Sería más limpio llevar esos helpers a `tests/conftest.py` o a un módulo `tests/utiles.py`. No es un fallo funcional.
- WARNING · `tests/test_contratos.py:420` · destino tester. El test de la clave con sustituto (CA-73, claves) hace `POST /empleados` pero está en `test_contratos.py`. Es coherente con la decisión del humano de mover CA-72 y CA-73 y no rompe nada. Si se quiere que cada fichero siga su recurso, convendría dejar esa parte en `test_empleados.py`.

## 5. Recomendaciones por destino

**Arquitecto:** nada. No hay ambigüedades ni contradicciones nuevas en la spec. §6.14, §7 y los CA-68 a CA-73 son coherentes con el código y los tests.

**Tester (opcionales, no bloquean):**
1. Mover los helpers compartidos (`SUSTITUTO`, `enviar_bytes`, `enviar_texto`, `comprobar_422_estandar`, `comprobar_error_de_campo`, `crear_empleado`, `crear_contrato`, `leer_fichero_valido`) a `tests/conftest.py` o a un módulo común, en vez de importarlos entre ficheros de test.
2. Decidir si el test de la clave de CA-73 debe quedarse en `test_contratos.py` (como está ahora) o volver a `test_empleados.py`.

**Desarrollador:** nada.

**Humano:** revisar los 2 WARNING anteriores. Son de organización de tests y no afectan a la entrega.

Informe devuelto sin crear ni modificar ficheros. Rutas auditadas: `C:\pp\Actividad1Bis\docs\spec.md`, `C:\pp\Actividad1Bis\docs\tareas.md`, `C:\pp\Actividad1Bis\app\main.py`, `C:\pp\Actividad1Bis\app\storage.py`, `C:\pp\Actividad1Bis\app\models.py`, `C:\pp\Actividad1Bis\app\routers\`, `C:\pp\Actividad1Bis\tests\`.
