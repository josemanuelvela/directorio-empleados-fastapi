# Tareas de implementación

En orden de implementación: cada tarea solo depende de las anteriores. Los `CA-xx` están definidos
en `docs/spec.md` (sección 8). Un CA puede necesitar varias tareas; se lista en la tarea que lo
completa (y, si procede, en las que aportan una parte).

## T-01. Modelos y enumerados

- **Qué**: crear los enums `Cargo` y `TipoContrato` (`StrEnum`) y los modelos `EmpleadoCrear`,
  `Empleado`, `ContratoCrear` y `Contrato` con las validaciones de las secciones 3 y 4 de la spec
  (`nombre` recortado de 1 a 100 caracteres, `EmailStr`, `salario_anual > 0`, `fecha_fin >= fecha_inicio`).
- **Ficheros**: `app/models.py` (nuevo).
- **Criterios**: base de CA-03 a CA-10, CA-30 a CA-33, CA-38, CA-39 (se verifican por HTTP en T-03 y T-08).
- **Hecho cuando**: `app/models.py` importa sin errores, los modelos tienen exactamente los campos de
  la spec y `mypy app` y Ruff pasan.

## T-02. Almacenamiento en JSON

- **Qué**: implementar en `app/storage.py` los almacenes `empleados: list[Empleado]` y
  `contratos: list[Contrato]`, `cargar()` (vacía y rellena en el sitio; fichero inexistente → vacío;
  corrupto → `ValueError` sin tocar el fichero) y `guardar()` (crea `app/db/`, escribe UTF-8 con
  `indent=2`), leyendo siempre `RUTA_DATOS` en cada llamada.
- **Ficheros**: `app/storage.py`.
- **Criterios**: CA-50, CA-51 (con T-03); base de CA-47 a CA-49 y CA-52.
- **Hecho cuando**: `cargar()` y `guardar()` cumplen la sección 6.12 de la spec y `mypy` y Ruff pasan.

## T-03. App con lifespan y alta de empleados

- **Qué**: añadir a `app/main.py` el lifespan que llama a `storage.cargar()` y registrar el router de
  empleados; crear ese router con `POST /empleados` (201, id = máximo + 1, `activo=true`, `guardar()`).
- **Ficheros**: `app/main.py`, `app/routers/empleados.py` (nuevo).
- **Criterios**: CA-01, CA-02, CA-03, CA-04, CA-05, CA-06, CA-07, CA-08, CA-09, CA-10, CA-47 (parte de
  empleados), CA-50, CA-51.
- **Hecho cuando**: los tests de esos CA pasan.

## T-04. Detalle de empleado

- **Qué**: `GET /empleados/{id}` con 404 `"Empleado no encontrado"` si no existe.
- **Ficheros**: `app/routers/empleados.py`.
- **Criterios**: CA-17, CA-18, CA-19.
- **Hecho cuando**: los tests de esos CA pasan.

## T-05. Baja lógica

- **Qué**: `DELETE /empleados/{id}` que pone `activo=false`, es idempotente, guarda y devuelve el
  empleado; 404 si no existe.
- **Ficheros**: `app/routers/empleados.py`.
- **Criterios**: CA-25, CA-26, CA-27, CA-48 (parte de `DELETE`).
- **Hecho cuando**: los tests de esos CA pasan.

## T-06. Listado de empleados con filtros

- **Qué**: `GET /empleados` con filtros opcionales `cargo` y `activo` combinados con Y, ordenado por `id`.
- **Ficheros**: `app/routers/empleados.py`.
- **Criterios**: CA-11, CA-12, CA-13, CA-14, CA-15, CA-16.
- **Hecho cuando**: los tests de esos CA pasan.

## T-07. Actualización de empleado

- **Qué**: `PUT /empleados/{id}` que sustituye `nombre`, `email` y `cargo` sin tocar `id` ni
  `activo`, guarda y devuelve 200; 404 si no existe.
- **Ficheros**: `app/routers/empleados.py`.
- **Criterios**: CA-20, CA-21, CA-22, CA-23, CA-24, CA-48 (parte de `PUT`).
- **Hecho cuando**: los tests de esos CA pasan.

## T-08. Registro de contratos

- **Qué**: crear el router de contratos con `POST /empleados/{id}/contratos` (201, `id_contrato`
  global = máximo + 1, `id_empleado` de la ruta, 404 si no existe, 409 si está de baja, `guardar()`)
  y registrarlo en `app/main.py`.
- **Ficheros**: `app/routers/contratos.py` (nuevo), `app/main.py`.
- **Criterios**: CA-29 (con T-09), CA-30, CA-31, CA-32, CA-33, CA-34, CA-35, CA-36, CA-37, CA-38,
  CA-39, CA-47 (parte de contratos).
- **Hecho cuando**: los tests de esos CA pasan.

## T-09. Listado de contratos con filtro de vencidos

- **Qué**: `GET /empleados/{id}/contratos` con filtro opcional `vencidos` (vencido = `fecha_fin` no
  nula y `< date.today()`), ordenado por `id_contrato`; 404 si el empleado no existe.
- **Ficheros**: `app/routers/contratos.py`.
- **Criterios**: CA-28, CA-29, CA-40, CA-41, CA-42, CA-43, CA-44, CA-45, CA-46.
- **Hecho cuando**: los tests de esos CA pasan.

## T-10. Persistencia completa y cierre de calidad

- **Qué**: comprobar que los datos sobreviven a un reinicio y que los ids continúan desde los datos
  cargados; dejar el código con docstrings, tipos completos y sin avisos.
- **Ficheros**: `app/storage.py`, `app/main.py`, `app/routers/*.py` (solo si hace falta ajustar).
- **Criterios**: CA-49, CA-52 y, como cierre, todos los CA-01 a CA-52.
- **Hecho cuando**: `uv run --no-sync python -m pytest -q` está al 100 % en verde,
  `uv run --no-sync python -m mypy app`, `uv run --no-sync ruff check .` y
  `uv run --no-sync ruff format --check .` no dan errores, y los tests no han creado
  `app/db/empleados.json`.

---

## Ronda de cambios D30 a D33

Las tareas T-01 a T-10 ya están implementadas y no se modifican. Estas tareas aplican las decisiones
D30 a D33 (la D30 sustituye a la D27) sobre el código existente.

## T-11. Errores 422 sin valores no finitos (D32)

- **Qué**: registrar en `app/main.py` un manejador de `RequestValidationError` que devuelva 422 con
  `{"detail": [...]}` como FastAPI, pasando a texto (`"NaN"`, `"Infinity"`, `"-Infinity"`) y de forma
  recursiva cada `float` no finito de los errores (§6.14).
- **Ficheros**: `app/main.py`.
- **Criterios**: CA-59; base de CA-58 (se completa en T-12).
- **Hecho cuando**: los tests de CA-59 pasan y los existentes siguen en verde.

## T-12. `salario_anual` finito (D31)

- **Qué**: exigir en `ContratoCrear` que `salario_anual` sea finito (`allow_inf_nan=False`, además de
  `gt=0`), lo que también hace corrupto un fichero con un salario no finito.
- **Ficheros**: `app/models.py`.
- **Criterios**: CA-58 (con T-11), CA-60.
- **Hecho cuando**: los tests de esos CA pasan y los existentes siguen en verde.

## T-13. Guardado atómico (D30)

- **Qué**: cambiar `guardar()` para que escriba en un fichero temporal de la misma carpeta que
  `RUTA_DATOS` y lo sustituya con `os.replace`, borrando el temporal y relanzando la excepción si algo
  falla (§6.13).
- **Ficheros**: `app/storage.py`.
- **Criterios**: CA-56, CA-57.
- **Hecho cuando**: los tests de esos CA pasan y los de persistencia (CA-47 a CA-52) siguen en verde.

## T-14. Exclusión mutua en las escrituras (D30)

- **Qué**: definir `cerrojo = threading.Lock()` en `app/storage.py` y envolver en
  `with storage.cerrojo:` todo el trabajo de las 4 escrituras (búsqueda del empleado, cálculo del id,
  cambio en memoria y `storage.guardar()`), llamando siempre a través del módulo `storage` (§6.13, §7).
- **Ficheros**: `app/storage.py`, `app/routers/empleados.py`, `app/routers/contratos.py`.
- **Criterios**: CA-53, CA-54, CA-55.
- **Hecho cuando**: los tests de esos CA pasan y los existentes siguen en verde.

## T-15. Día de hoy sustituible (D33)

- **Qué**: añadir a `app/routers/contratos.py` la función pública `hoy() -> date` (devuelve
  `date.today()`) y usarla en cada petición de `GET /empleados/{id}/contratos` (§6.15).
- **Ficheros**: `app/routers/contratos.py`.
- **Criterios**: CA-61, CA-62.
- **Hecho cuando**: los tests de esos CA pasan y CA-40 a CA-42 siguen en verde.

## T-16. Cierre de calidad de la ronda D30 a D33

- **Qué**: comprobar el conjunto tras T-11 a T-15: docstrings, tipos completos y sin avisos.
- **Ficheros**: `app/main.py`, `app/models.py`, `app/storage.py`, `app/routers/*.py` (solo si hace
  falta ajustar).
- **Criterios**: todos los CA-01 a CA-62.
- **Hecho cuando**: `uv run --no-sync python -m pytest -q` está al 100 % en verde,
  `uv run --no-sync python -m mypy app`, `uv run --no-sync ruff check .` y
  `uv run --no-sync ruff format --check .` no dan errores, `pyproject.toml` no ha cambiado (sin
  dependencias nuevas) y los tests no han creado `app/db/empleados.json` ni temporales en `app/db/`.

---

## Ronda de cambios D34

Las tareas T-01 a T-16 ya están implementadas y no se modifican. Esta tarea aplica la decisión D34
sobre el código existente.

## T-17. Reintento de `os.replace` ante `PermissionError` (D34)

- **Qué**: añadir a `app/storage.py` la constante `INTENTOS_REEMPLAZO = 5` y la función pública
  `pausa(segundos: float) -> None` (llama a `time.sleep`), y cambiar `guardar()` para que reintente
  `os.replace` con el mismo temporal solo ante `PermissionError`, hasta 5 intentos en total, llamando
  a `pausa(0.05 * n)` entre intentos; si fallan todos, o ante cualquier otro error, borra el temporal
  y relanza la excepción (§6.13, §7).
- **Ficheros**: `app/storage.py`.
- **Criterios**: CA-63, CA-64, CA-65, CA-66, CA-67; CA-56 y CA-57 siguen en verde.
- **Hecho cuando**: los tests de CA-63 a CA-67 pasan, `uv run --no-sync python -m pytest -q` está
  al 100 % en verde, `uv run --no-sync python -m mypy app`, `uv run --no-sync ruff check .` y
  `uv run --no-sync ruff format --check .` no dan errores, `pyproject.toml` no ha cambiado y los
  tests no dejan temporales en `app/db/` ni crean `app/db/empleados.json`.

---

## Ronda de cambios D35

Las tareas T-01 a T-17 ya están implementadas y no se modifican. Esta tarea aplica la decisión D35
sobre el código existente.

## T-18. Sustitutos Unicode sueltos en la entrada: 422 sin guardar nada (D35)

- **Qué**: hacer que `nombre` y `email` de `EmpleadoCrear` rechacen (422, `loc` en su campo) las
  cadenas que no se pueden codificar en UTF-8, si Pydantic o `EmailStr` no lo hacen ya, y ampliar
  la sustitución recursiva del manejador de `RequestValidationError` para que, además de los
  `float` no finitos, convierta cada `str` no codificable en UTF-8 (valores y claves de
  diccionarios, listas y tuplas) con `encode("utf-8", "backslashreplace").decode("utf-8")`
  (§3.1, §6.14).
- **Ficheros**: `app/models.py`, `app/main.py`.
- **Criterios**: CA-68, CA-69, CA-70, CA-71, CA-72, CA-73; CA-58 y CA-59 siguen en verde.
- **Hecho cuando**: los tests de CA-68 a CA-73 pasan, `uv run --no-sync python -m pytest -q` está
  al 100 % en verde, `uv run --no-sync python -m mypy app`, `uv run --no-sync ruff check .` y
  `uv run --no-sync ruff format --check .` no dan errores, `pyproject.toml` no ha cambiado y los
  tests no crean `app/db/empleados.json`.
