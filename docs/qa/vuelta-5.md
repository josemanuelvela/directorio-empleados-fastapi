# Informe QA — Directorio de empleados y contratos (vuelta 5)

**Veredicto global:** OK con warnings
**Resumen:** 67 CA y 17 tareas OK · 0 KO · 1 WARNING (menor)

La ronda D34 está bien implementada y cubierta por tests. No he encontrado regresiones en CA-01 a CA-62. No modifiqué ningún fichero.

## 1. Herramientas ejecutadas
| Herramienta | Comando | Resultado |
|---|---|---|
| Entorno | `uv run --no-sync python --version` | Python 3.13.18; existe `.venv`; `os.name` = `nt` |
| pytest (3 ejecuciones) | `uv run --no-sync python -B -m pytest -q -p no:cacheprovider` | 98 passed las tres veces (4,24 s, 4,20 s y 6,62 s), sin fallos intermitentes |
| mypy | `uv run --no-sync python -B -m mypy --cache-dir=nul app` | Success: no issues found in 7 source files |
| Ruff lint | `uv run --no-sync ruff check --no-fix --no-cache .` | All checks passed |
| Ruff formato | `uv run --no-sync ruff format --check --diff --no-cache .` | 23 files already formatted |
| git | `git status --short` y `ls app/db` | Árbol limpio. `app/db/` no existe, así que los tests no crean ni cambian `empleados.json` ni dejan temporales. |

## 2. Rúbrica
| Criterio | CA | Tests | Veredicto |
|---|---|---|---|
| 1. Modelo Empleado | CA-01, 03 a 10, 24, 59 | `tests/test_empleados.py` líneas 54 a 160 y 572 a 607, todos pasan | OK |
| 2. Modelo Contrato y relación | CA-29 a 40, 58, 59 | `tests/test_contratos.py` líneas 40 a 190 y 285 a 324, todos pasan | OK |
| 3. CRUD de empleados | CA-01 a 28, 53 | `tests/test_empleados.py`, todos pasan | OK |
| 4. Endpoints de contratos | CA-29, 36 a 46, 54, 61, 62 | `tests/test_contratos.py`, todos pasan | OK |
| 5. Pruebas obligatorias | CA-01, CA-03, CA-13, CA-29 | `test_alta_empleado_correcta` (línea 54), `test_alta_empleado_rechazada` (85), `test_listado_filtra_por_cargo_y_activo` (180), `test_registrar_contrato_empleado_existente` (`tests/test_contratos.py:40`). Todos pasan. | OK |
| Persistencia con D30, D31 y D34 | CA-47 a 52, 55 a 57, 60, 63 a 67 | Ver sección 3 | OK |

- **Nombres de las 4 pruebas obligatorias:** compruebo que los tests existen y pasan. Los nombres que fija `.claude/agents/tester.md` no los he leído en esta vuelta. Los nombres de arriba son los que tienen los tests.
- **Decisión D34:** `docs/enunciado.md` queda cubierta por CA-63 a CA-67.

## 3. Spec ↔ código ↔ tests
Los CA se agrupan por bloque. Todos pasan y todos son OK, sin destino pendiente.

| CA | Requisito (resumen) | Implementación | Test | Veredicto | Destino | Detalle |
|---|---|---|---|---|---|---|
| CA-01 a 10 | Alta, validaciones, ids, ignorar `id` y `activo` | `app/models.py:27-41`, `app/routers/empleados.py:19-27` | `tests/test_empleados.py:54-160` | OK | — | `nombre` se recorta con 1 a 100 caracteres, `EmailStr`, enum `Cargo`; 201. |
| CA-11 a 16 | Listado y filtros combinados con Y | `empleados.py:30-40` | `tests/test_empleados.py:163-218` | OK | — | Ordenado por `id`. |
| CA-17 a 19 | Detalle y 404 | `empleados.py:11-16, 43-46` | `tests/test_empleados.py:223-243` | OK | — | Mensaje exacto "Empleado no encontrado". |
| CA-20 a 24 | `PUT` | `empleados.py:49-58` | `tests/test_empleados.py:254-308` | OK | — | No cambia `id` ni `activo`. |
| CA-25 a 28 | `DELETE` idempotente | `empleados.py:61-68` | `tests/test_empleados.py:311-346` | OK | — | |
| CA-29 a 39 | Registro de contratos, 404 y 409 | `app/routers/contratos.py:19-30`, `app/models.py:44-65` | `tests/test_contratos.py:40-186` | OK | — | El orden 422, 404, 409 se cumple. |
| CA-40 a 46 | Listado de contratos y filtro `vencidos` | `contratos.py:33-46` | `tests/test_contratos.py:189-242` | OK | — | |
| CA-47 a 52 | Persistencia | `app/storage.py:29-82` | `tests/test_empleados.py:349-430` | OK | — | |
| CA-53 y 54 | Concurrencia (con 20 hilos) | `with storage.cerrojo` en las 4 escrituras | `tests/test_empleados.py:476`, `tests/test_contratos.py:248` | OK | — | Pueden pasar por azar (N-13, ya decidido). |
| CA-55 | `guardar()` con el cerrojo adquirido | `empleados.py:22, 52, 64` y `contratos.py:22` llaman a `storage.guardar()` por el módulo. `guardar()` no adquiere el cerrojo. | `tests/test_empleados.py:491` | OK | — | Test determinista. |
| CA-56 y 57 | Guardado atómico y fallo al guardar | `storage.py:61-82` | `tests/test_empleados.py:519-560` | OK | — | Sin regresión con el reintento: `OSError` sin reintento, temporal borrado. |
| CA-58 a 60 | Valores no finitos | `models.py:49` (`allow_inf_nan=False`), `main.py:29-48` | `tests/test_empleados.py:572-625`, `tests/test_contratos.py:285-324` | OK | — | |
| CA-61 y 62 | Frontera de «vencido» con `hoy()` | `contratos.py:14-16, 37` | `tests/test_contratos.py:347-365` | OK | — | |
| CA-63 | Fallo transitorio: 3 llamadas y pausas `[0.05, 0.10]` | `storage.py:72-79` | `test_reintento_fallo_transitorio` (`tests/test_empleados.py:665`) | OK | — | Mismo origen, destino `RUTA_DATOS`, contenido y carpeta comprobados. |
| CA-64 | Éxito en el 5.º intento: 5 llamadas y 4 pausas | `storage.py:72-79` | `test_reintento_exito_en_el_ultimo_intento` (`tests/test_empleados.py:688`) | OK | — | Pausas estrictamente crecientes. |
| CA-65 | Fallo persistente: propaga `PermissionError`, 5 llamadas, 4 pausas | `storage.py:76-82` | `test_reintento_fallo_persistente_propaga_permission_error` (`tests/test_empleados.py:704`) | OK | — | Sin pausa tras el 5.º intento; el contenido previo se conserva byte a byte. |
| CA-66 | Respuesta 500 | Igual que CA-65 | `test_reintento_fallo_persistente_responde_500` (`tests/test_empleados.py:721`) | OK | — | Usa `client_sin_excepciones`. |
| CA-67 | Otro `OSError` sin reintento | `storage.py:76` solo captura `PermissionError` | `test_otro_oserror_no_se_reintenta` (`tests/test_empleados.py:740`) | OK | — | 1 llamada, `pausas == []`, comprueba que no es `PermissionError`. |

**Tareas:** T-01 a T-17 implementadas. T-17 (`INTENTOS_REEMPLAZO = 5` en `app/storage.py:19`, `pausa()` en `:24`) cumple §6.13, §7 y las notas N-10 y N-15 a N-20:
- El mismo temporal se usa en todos los intentos.
- Las pausas son `0.05 * intento`, y el 5.º intento fallido relanza sin pausa.
- Cualquier fallo borra el temporal y relanza.
- `guardar()` llama a `pausa` por su nombre de módulo.
- `pyproject.toml` no ha cambiado (git limpio).

**Spec:** no he encontrado ambigüedades ni contradicciones nuevas en la spec.

## 4. Reglas del proyecto, calidad técnica y estilo
- **OK** · Reglas de `AGENTS.md`:
  - Tipos completos y `response_model` en todos los endpoints.
  - `status_code=201` en las dos altas.
  - `HTTPException` con los mensajes de la spec: `app/routers/empleados.py:16` y `app/routers/contratos.py:25`.
  - Modelos de entrada y de salida separados; enums `StrEnum`; docstring en cada módulo y función pública.
  - Sin `# type: ignore`, `# noqa`, `except:` sin tipo ni `request.json()` (grep sobre `app/` y `tests/`).
  - Nombres en español sin tildes.
- **OK** · Persistencia:
  - `RUTA_DATOS` se calcula con `Path(__file__)` (`app/storage.py:14`).
  - `cargar()` va en el lifespan (`app/main.py:20`).
  - Se llama a `guardar()` tras cada cambio.
  - Los tests usan un fichero temporal mediante la fixture `autouse` de `tests/conftest.py:13-18`.
- **OK** · Calidad técnica:
  - Pydantic v2 (`model_dump`, `model_validate`, `model_validator`); no hay `.dict()`, `class Config` ni `@validator`.
  - Los endpoints son `def`, como pide la spec.
  - Las dos `async def` de `app/main.py:18` y `:43` no hacen llamadas bloqueantes.
  - `time.sleep` solo aparece en `pausa()` (`app/storage.py:26`) y los tests la sustituyen.
  - Los tests están aislados: tres ejecuciones consecutivas dieron el mismo resultado.
- **WARNING** · `tests/test_empleados.py:633-642` · destino tester (o humano, si se acepta) — el helper `sustituir_pausa_y_replace` tiene una docstring de varias líneas. `AGENTS.md` pide una docstring de una línea. Ruff no lo marca y no afecta a ningún CA. Es menor y puede aceptarse sin cambios.
- **Decisiones del humano que no cuento como hallazgo:** N-13 (CA-53 y 54 pueden pasar por azar), W-01 de la vuelta 4 (los helpers de tests viven en `tests/test_empleados.py` y `test_contratos.py` los importa de ahí), W-02 y W-03 de la vuelta 4, y N-15 a N-20.

## 5. Recomendaciones por destino
- **KO:** ninguno.
- **Arquitecto:** nada.
- **Desarrollador:** nada.
- **Tester:** opcional, resumir a una línea la docstring de `sustituir_pausa_y_replace` (WARNING de la sección 4).
- **Humano:** decidir si acepta ese WARNING menor. Con eso la ronda D34 puede cerrarse.

Ficheros auditados en `C:\pp\Actividad1Bis\`: `app/storage.py`, `app/main.py`, `app/models.py`, `app/routers/empleados.py`, `app/routers/contratos.py`, `tests/conftest.py`, `tests/test_empleados.py`, `tests/test_contratos.py`, `docs/spec.md` y `docs/tareas.md`.
