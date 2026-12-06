# Informe QA — Directorio de empleados y contratos (vuelta 4)

**Veredicto global:** OK con warnings
**Resumen:** 62 CA y 5 criterios de la rúbrica en OK · 0 KO · 3 WARNING

## 1. Herramientas ejecutadas

El entorno es correcto: `.venv` existe, Python es 3.13.18 y `os.name` es `nt`. Todos los comandos llevaron `--no-sync`, `-B` y sin caché.

| Herramienta | Comando | Resultado |
|---|---|---|
| pytest (3 ejecuciones, por la concurrencia) | `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` | 93 passed las 3 veces (3,3 s, 5,6 s y 4,0 s). Sin fallos intermitentes. |
| mypy | `uv run --no-sync python -B -m mypy --cache-dir=nul app` | Success: no issues found in 7 source files |
| Ruff lint | `uv run --no-sync ruff check --no-fix --no-cache .` | All checks passed! |
| Ruff formato | `uv run --no-sync ruff format --check --diff --no-cache .` | 22 files already formatted |
| git | `git status --short` | Limpio. `app/db/` no existe, así que los tests no han creado `empleados.json` ni temporales. |
| git | `git diff --stat HEAD~3 -- pyproject.toml` | Sin cambios: no hay dependencias nuevas (T-16). |
| grep de reglas | `type: ignore`, `noqa`, `except:`, `request.json`, `.dict()`, `class Config`, `@validator` | Ninguna coincidencia en `app/` ni en `tests/`. |

## 2. Rúbrica

| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1. Modelo Empleado | CA-01, 03★, 04 a 10, 24, 59 | `test_alta_*`, `test_actualizar_invalido_no_cambia_datos`, `test_alta_con_valores_no_finitos_da_422`. Pasan. | OK |
| 2. Modelo Contrato y relación | CA-29★, 30 a 40, 58, 59 | `test_contrato_*`, `test_registrar_contrato_empleado_existente`, `test_salario_no_finito_da_422`. Pasan. | OK |
| 3. CRUD de empleados | CA-01★, 02, 11 a 28, 53 | `test_listado_*`, `test_detalle_*`, `test_actualizar_*`, `test_baja_*`, `test_altas_concurrentes_ids_unicos`. Pasan. | OK |
| 4. Endpoints de contratos | CA-29★, 36, 37, 40 a 46, 54, 61, 62 | `test_listado_contratos_*`, `test_contratos_concurrentes_ids_unicos`, `test_frontera_vencido_*`. Pasan. | OK |
| 5. Pruebas pytest obligatorias | CA-01, CA-03, CA-13, CA-29 | `test_alta_empleado_correcta`, `test_alta_empleado_rechazada`, `test_listado_filtra_por_cargo_y_activo` y `test_registrar_contrato_empleado_existente`. Existen y pasan. | OK |

No he leído `.claude/agents/tester.md` en esta vuelta. Los cuatro nombres de la tabla salen de la lista de tests de `tests/test_empleados.py` y `tests/test_contratos.py`, y sus CA son los de la spec.

## 3. Spec ↔ código ↔ tests

Agrupo los CA de cada bloque cuando comparten implementación y test.

| CA | Requisito (resumen) | Implementación | Test | Veredicto | Destino | Detalle |
|---|---|---|---|---|---|---|
| CA-01 a 10 | Alta, validaciones, ids, ignorar `id` y `activo`, 4 cargos | `app/models.py:27-41`, `app/routers/empleados.py:19-27` | `tests/test_empleados.py:54-160` | OK | — | `nombre` se recorta con `StringConstraints` (1 a 100). `status_code=201`. |
| CA-11 a 16 | Listado con filtros combinados y 422 | `app/routers/empleados.py:30-40` | `tests/test_empleados.py:163-220` | OK | — | |
| CA-17 a 19 | Detalle, 404 con mensaje exacto (incluidos `0` y `-1`), 422 | `app/routers/empleados.py:11-16`, `43-46` | `tests/test_empleados.py:223-243` | OK | — | |
| CA-20 a 24 | `PUT` sin tocar `id` ni `activo`, 404, 422 sin efecto | `app/routers/empleados.py:49-58` | `tests/test_empleados.py:254-308` | OK | — | |
| CA-25 a 28 | Baja lógica idempotente, 404, contratos conservados | `app/routers/empleados.py:61-68` | `tests/test_empleados.py:311-345` | OK | — | |
| CA-29 a 39 | Registro de contratos, 404, 409, 422, ids globales | `app/models.py:44-65`, `app/routers/contratos.py:19-30` | `tests/test_contratos.py:40-175` | OK | — | El orden 422, 404, 409 se cumple. |
| CA-40 a 46 | Listado de contratos y filtro `vencidos` | `app/routers/contratos.py:33-46` | `tests/test_contratos.py:179-242` | OK | — | |
| CA-47 a 52 | Persistencia, reinicio, fichero inexistente o corrupto, ids desde el máximo | `app/storage.py:21-67`, `app/main.py:17-21` | `tests/test_empleados.py:349-430` | OK | — | |
| CA-53 | 20 altas simultáneas dan ids únicos | `app/routers/empleados.py:22-27` (`with storage.cerrojo`) | `tests/test_empleados.py:476-488` | OK | — | Puede pasar por azar (N-13, decisión del humano). |
| CA-54 | 20 contratos simultáneos dan ids únicos | `app/routers/contratos.py:22-30` | `tests/test_contratos.py:248-261` | OK | — | Igual que CA-53. |
| CA-55 | `guardar()` se llama con el cerrojo cerrado, 4 veces | `app/storage.py:18`; las 4 escrituras, búsqueda y 404/409 incluidos, van dentro del `with`; `storage.guardar()` se llama a través del módulo | `tests/test_empleados.py:491-516` | OK | — | Prueba determinista. |
| CA-56 | `os.replace` con temporal en la misma carpeta | `app/storage.py:53-64` | `tests/test_empleados.py:519-538` | OK | — | |
| CA-57 | Fallo en el guardado: fichero intacto y sin temporales | `app/storage.py:63-67` borra el temporal y relanza | `tests/test_empleados.py:541-560` | OK | — | Compara los bytes. |
| CA-58 | `salario_anual` no finito da 422 y JSON estándar | `app/models.py:49` (`gt=0, allow_inf_nan=False`), `app/main.py:29-48` | `tests/test_contratos.py:276-301` | OK | — | Comprueba `loc`, `input` y `[]` posterior. |
| CA-59 | Sin 500 con `NaN` o infinitos en cualquier campo | Manejador de `RequestValidationError` con sustitución recursiva, `app/main.py:42-48` | `tests/test_empleados.py:563-607`, `tests/test_contratos.py:304-324` | OK | — | Ver W-02. |
| CA-60 | Fichero con salario `NaN` o `Infinity` es corrupto y no se modifica | `app/models.py:49`, `app/storage.py:37-40` | `tests/test_empleados.py:610-625` | OK | — | |
| CA-61 y CA-62 | Frontera de «vencido» con `hoy()` fijado | `app/routers/contratos.py:14-16` y `37` (`hoy()` en cada petición) | `tests/test_contratos.py:347-365` | OK | — | |
| T-11 a T-16 | Tareas de la ronda D30 a D33 | Implementadas | — | OK | — | `pyproject.toml` sin cambios. No hay `app/db/` ni temporales. |

Los 52 CA anteriores (CA-01 a CA-52) siguen en verde, sin regresiones.

## 4. Reglas del proyecto, calidad técnica y estilo

- OK · Tipos completos, `response_model` en todos los endpoints, `status_code=201` en las dos altas, `HTTPException` con los mensajes exactos de la spec. Entrada y salida separadas (`EmpleadoCrear`/`Empleado`, `ContratoCrear`/`Contrato`). Docstring en todos los módulos y funciones públicas.
- OK · Persistencia: `RUTA_DATOS` con `Path(__file__)` (`app/storage.py:13`), carga en el lifespan, `guardar()` tras cada escritura. `guardar()` y `cargar()` no adquieren el cerrojo. Una fixture `autouse` apunta a un fichero temporal (`tests/conftest.py:13-18`).
- OK · Pydantic v2 (`model_dump`, `model_validate`, `model_validator`). Los endpoints son `def` síncronos. El único `async def` que hay, el manejador de errores de `app/main.py:43`, no bloquea.
- OK · Nombres en español sin tildes ni ñ.
- OK · Aislamiento: cada test usa su propio `tmp_path`, y `cargar()` vacía los almacenes.
- WARNING W-01 · `tests/test_contratos.py:11` · destino humano. Importa helpers de `tests/test_empleados.py`, lo que acopla los dos ficheros. Es la convención aceptada por el humano en esta ronda, así que no es hallazgo. Solo lo anoto para que se revise al final.
- WARNING W-02 · `tests/test_contratos.py:304-324` y `tests/test_empleados.py:563-577` · destino tester. Los casos de CA-59 sobre `fecha_inicio`, `fecha_fin` y `tipo` y sobre `email`/`cargo` solo comprueban 422, JSON estándar y la forma de los errores. No verifican el `input` sustituido. La spec solo lo exige para `nombre` y para los campos que faltan, y esos dos sí se prueban. Por tanto no incumple la spec, pero la cobertura es mejorable.
- WARNING W-03 · `docs/spec.md:101-103` y `docs/spec.md:417-418` · destino arquitecto. Dentro de §5 la forma de `detail` se comprueba «solo en CA-58 y CA-59». Eso es coherente con los CA, pero CA-58 no aclara que, para `-Infinity`, el `input` esperado es `"-Infinity"`. El caso `-Infinity` está en la lista pero sin valor de `input`. El test usa `"-Infinity"`, que es lo razonable. Conviene precisarlo en la spec.

## 5. Recomendaciones por destino

- **Arquitecto**
  1. W-03: indicar en CA-58 el `input` esperado para `-Infinity`.
- **Tester**
  1. W-02: opcionalmente, comprobar el `input` sustituido en los casos de CA-59 con `fecha_inicio`, `fecha_fin`, `tipo`, `email` y `cargo`.
- **Desarrollador**
  - Sin acciones.
- **Humano**
  1. W-01: confirmar al final si se mantiene la importación de helpers entre ficheros de test.
  2. Recordatorio sobre N-13, decisión ya tomada: CA-53 y CA-54 no son deterministas. CA-55 cubre el cerrojo.

Ficheros auditados:
- Código: `C:\pp\Actividad1Bis\app\main.py`, `models.py`, `storage.py`, `routers\empleados.py` y `routers\contratos.py`.
- Tests: `C:\pp\Actividad1Bis\tests\conftest.py`, `test_empleados.py` y `test_contratos.py`.
- Docs: `C:\pp\Actividad1Bis\docs\spec.md` y `docs\tareas.md`.
