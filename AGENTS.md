# Directorio de empleados y contratos con FastAPI (Actividad 1, módulo 2)

API REST que administra el directorio de empleados de una empresa y los contratos laborales de cada
uno, con datos guardados en `app/db/empleados.json`.

- Entrada: `docs/enunciado.md` (enunciado, rúbrica y «Decisiones del humano» sobre lo que el
  enunciado no concreta). Ningún agente lo modifica.
- Prioridad: cumplir los **5 criterios de la rúbrica** antes que cualquier extra.
- Guía del humano (preparación, prompts de cada fase, decisiones y entrega): `docs/flujo.md`.

## Stack

- Python **3.13** (la actividad admite 3.13 o 3.14; usamos 3.13 por ser la rama estable de seguridad).
- FastAPI (`fastapi[standard]`) y Pydantic v2. Tests con pytest y `TestClient`; tipos con mypy;
  lint y formato con **Ruff**, configurado en `pyproject.toml`. Lo que comprueba Ruff no se repite aquí.
- Entorno y dependencias con **uv**. Las declara el arquitecto en `pyproject.toml`; el humano crea el
  `.venv` e instala.

## Entorno

**No actives el entorno ni escribas la ruta del `.venv`**: cada comando que lanzas se ejecuta en una
shell nueva y la activación se pierde. Ejecuta todo con `uv run --no-sync`, que usa el `.venv` del
proyecto sin instalar nada.

- ✘ `python`, `pytest`, `ruff` o `pip` a secas: usarían lo instalado en el sistema.
- ✘ `uv add`, `uv sync`, `uv pip` o `uv run` sin `--no-sync`: instalan paquetes.
- El arquitecto no ejecuta comandos. Los demás agentes, antes de ejecutar nada, comprueban que existe
  la carpeta `.venv` (si no, **paran y avisan**: `uv run` sin `.venv` lo crearía vacío) y que
  `uv run --no-sync python --version` es 3.13.

## Carpetas

| Ruta | Para qué | Quién escribe |
|---|---|---|
| `docs/enunciado.md`, `docs/flujo.md` | Entrada del proyecto y guía del humano | Solo el humano |
| `docs/spec.md`, `docs/tareas.md` | Especificación (fuente de verdad) y tareas | arquitecto |
| `pyproject.toml`, `README.md` | Dependencias y configuración; documentación de la entrega | arquitecto |
| `app/main.py` | Crea la app, el lifespan y registra los routers | arquitecto (esqueleto), desarrollador |
| `app/storage.py` | Carga y guardado de `app/db/empleados.json` | arquitecto (esqueleto), desarrollador |
| `app/models.py` | Modelos Pydantic `Empleado`, `Contrato` y enums de cargo y tipo | desarrollador |
| `app/routers/empleados.py`, `app/routers/contratos.py` | Endpoints de `/empleados` y de `/empleados/{id}/contratos` | desarrollador |
| `tests/` | `conftest.py`, `test_empleados.py`, `test_contratos.py` | tester |
| `.claude/` | Subagentes (`agents/`) y configuración: permisos y atribución (`settings.json`) | Solo el humano |

## Persistencia en `app/db/empleados.json`

- Un único fichero con dos listas: `{"empleados": [...], "contratos": [...]}`.
- La ruta se calcula desde el código (`Path(__file__)`), nunca relativa al directorio de arranque.
- Los datos se cargan al iniciar (lifespan) y se guardan tras cada cambio.
- Los tests nunca escriben en el fichero real: usan un fichero temporal.

## Comandos

| Acción | Orden |
|---|---|
| Arrancar la API | `uv run --no-sync fastapi dev` → http://127.0.0.1:8000/docs |
| Ejecutar tests | `uv run --no-sync python -m pytest -q` |
| Ejecutar un test | `uv run --no-sync python -m pytest -q tests/<fichero>.py::<test>` |
| Comprobar tipos | `uv run --no-sync python -m mypy app` |
| Comprobar lint y formato | `uv run --no-sync ruff check .` y `uv run --no-sync ruff format --check .` |
| Corregir lint y formato (solo en tu carpeta) | `uv run --no-sync ruff check --fix <carpeta>` y `uv run --no-sync ruff format <carpeta>` |

Usa siempre `python -m pytest` (no `pytest` a secas): así la raíz del proyecto entra en el
`sys.path` y `import app` funciona. Usa `-q` para no llenar el contexto con salidas largas.

## Reglas

### Siempre

- Toca solo los ficheros de tu zona (ver «Carpetas» y «Subagentes») y solo los necesarios para tu tarea.
- Nombres de código y documentación en español, sin tildes ni ñ en identificadores:
  `crear_empleado` (correcto), `crear_empleado_nuevo_año` (incorrecto), `create_employee` (incorrecto).
- Ante una ambigüedad, no la resuelvas inventando: el arquitecto la anota en `docs/spec.md` como duda
  abierta; los demás, en su informe. Toma la opción más simple e indica que es una suposición.
- Antes de terminar, ejecuta los tests, mypy y Ruff que te correspondan y comprueba el resultado.
- Al terminar, devuelve el informe que pide tu fichero de agente y **para**.

### Preguntar antes (al humano)

- Añadir, quitar o cambiar dependencias: `pyproject.toml` solo lo escribe el arquitecto al principio.
- Cambiar un endpoint, un campo, un código de respuesta o un mensaje que fija la spec.
- Borrar ficheros.

### Nunca

- Instalar paquetes ni crear el `.venv`.
- Modificar un test para que pase. Si un test parece incorrecto, para y explícalo.
- Añadir endpoints o funcionalidades que el enunciado no pide: van a «Fuera de alcance» de la spec.
- Refactorizar o «mejorar» código fuera de tu tarea: proponlo en el informe.
- Usar `# type: ignore`, `# noqa` o `except:` sin tipo de excepción.
- Leer ficheros `.env` o escribir secretos en el código.
- Hacer commits si eres un subagente.

## Código

Es código de entrega: tiene que quedar limpio, tipado y documentado.

- Anotaciones de tipo **completas**: parámetros y retorno de todas las funciones, y colecciones
  anotadas (`empleados: list[Empleado] = []`).
- El body se recibe como modelo Pydantic (`def crear_empleado(datos: EmpleadoCrear) -> Empleado`).
  ✘ Leer `request.json()` a mano.
- Cada endpoint declara `response_model`. Las altas usan `status_code=201`. Un recurso inexistente
  lanza `HTTPException(status_code=404, detail=...)` con el mensaje exacto de la spec.
- Modelos de entrada separados de los de salida (`EmpleadoCrear` / `Empleado`,
  `ContratoCrear` / `Contrato`). Validaciones con `Field(...)` y `EmailStr`; enums de texto (`StrEnum`).
- Una docstring de una línea en cada módulo, endpoint y función pública. Sin comentarios que repitan
  lo que dice el código.
- Código directo y legible; no inventes abstracciones que la spec no pida.
- `mypy`, `ruff check` y `ruff format --check` sin errores.

## Subagentes y orquestación

Patrón **secuencial** (flujo SDD): cada fase necesita la salida de la anterior (spec → tests → código
→ revisión), así que no se pueden paralelizar. El orquestador es la sesión principal y **solo lanza
subagentes cuando el humano lo pide**. Los subagentes no se lanzan entre ellos: cada uno devuelve su
informe y para. Los commits los hace solo la sesión principal, cuando el humano lo pide o al cerrar
cada fase de una cadena.

| Orden | Subagente | Lee | Produce | No toca |
|---|---|---|---|---|
| 1 | `arquitecto` | `docs/enunciado.md` | `docs/spec.md`, `docs/tareas.md`, `pyproject.toml`, `README.md`, esqueleto vacío | lógica de negocio, `tests/` |
| 2 | `tester` | spec y tareas | `tests/` en fase roja (todos fallan) | `app/`, `docs/`, `README.md`, `pyproject.toml` |
| 3 | `desarrollador` | spec, tareas y `tests/` | código en `app/` hasta el 100 % en verde | `tests/`, `docs/`, `README.md`, `pyproject.toml` |
| 4 | `qa-tester` | spec, tareas, código y tests | informe OK / KO / WARNING **en su respuesta** | nada: es de solo lectura |

Cómo se lanzan (prompts en `docs/flujo.md`):

- **`arquitecto`, siempre solo.** El humano revisa la spec (el punto de control más importante) y crea el `.venv`.
- **`tester` → `desarrollador` → `qa-tester`, encadenados** cuando el humano lo pide en un solo
  prompt. La sesión principal pasa a la fase siguiente solo si la anterior **termina bien**, y hace
  un commit al cerrar cada fase («Tester: fase roja», «Desarrollador: verde», «QA vuelta N»):

| Fase | Termina bien si… |
|---|---|
| `tester` | todos los tests fallan por una aserción, 0 errores, existen las 4 pruebas de la rúbrica y no plantea dudas. En una ronda de cambios sobre código ya implementado: los tests nuevos fallan por una aserción y los existentes siguen pasando, salvo los que justifique en su informe |
| `desarrollador` | 100 % en verde, mypy y Ruff sin errores, y sin conflictos con los tests |
| `qa-tester` | veredicto OK u «OK con warnings» (los WARNING los revisa el humano al final) |

Como el `qa-tester` es de solo lectura, la sesión principal guarda su informe completo, tal cual,
en `docs/qa/vuelta-N.md` y lo incluye en el commit «QA vuelta N».

**Bucle automático ante un KO del QA** (máximo 3 vueltas de QA):

1. Cada hallazgo KO va a su destino: tests → `tester`, código → `desarrollador`. Si hay de los dos,
   primero el tester; si después no está todo en verde, también el desarrollador.
2. Después, el `qa-tester` de la vuelta siguiente. Commits: «Tester: corrección vuelta N»,
   «Desarrollador: corrección vuelta N», «QA vuelta N».
3. Si la vuelta 3 sigue en KO, para.

En cualquier otro caso la sesión principal **para**, muestra el informe completo y decide el humano:
si una fase no termina bien, si el tester plantea dudas (→ `arquitecto` y después `tester`) o si un
hallazgo del QA tiene destino `arquitecto` o `humano`. La spec solo cambia con revisión humana: el
arquitecto crea tareas nuevas si las afectadas ya están implementadas.
