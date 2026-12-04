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
