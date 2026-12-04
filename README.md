# Directorio de empleados y contratos (Actividad 1, módulo 2)

## Descripción

API REST hecha con FastAPI que gestiona el directorio de empleados de una empresa (alta, listado
con filtros por cargo y estado, detalle, actualización y baja lógica) y los contratos laborales de
cada empleado (registro y listado con filtro de vencidos). Los datos se guardan en
`app/db/empleados.json`: se cargan al arrancar y se guardan tras cada cambio.

## Requisitos

- Python 3.13.
- [uv](https://docs.astral.sh/uv/) (recomendado) o pip.

## Instalación

Con uv (crea el `.venv` e instala las dependencias, incluidas las de desarrollo):

```powershell
uv sync
```

Con pip (`requirements.txt` se genera en la entrega con `uv export` e incluye las dependencias de
desarrollo):

```powershell
python -m venv .venv
.venv\Scripts\activate          # en Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```powershell
uv run fastapi dev
```

La API queda en http://127.0.0.1:8000 y la documentación interactiva en
http://127.0.0.1:8000/docs. Con pip y el entorno activado: `fastapi dev`.

## Tests y calidad

```powershell
uv run python -m pytest -q          # tests
uv run python -m mypy app           # tipos
uv run ruff check .                 # lint
uv run ruff format --check .        # formato
```

Con pip y el entorno activado, las mismas órdenes sin `uv run` (por ejemplo, `python -m pytest -q`).

Los tests usan un fichero de datos temporal: nunca escriben en `app/db/empleados.json`.

## Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| `POST` | `/empleados` | Da de alta un empleado (201). |
| `GET` | `/empleados` | Lista los empleados; filtros opcionales `cargo` y `activo`. |
| `GET` | `/empleados/{id}` | Devuelve un empleado (404 si no existe). |
| `PUT` | `/empleados/{id}` | Actualiza nombre, email y cargo de un empleado. |
| `DELETE` | `/empleados/{id}` | Baja lógica: pone `activo=false`. |
| `POST` | `/empleados/{id}/contratos` | Registra un contrato para el empleado (201). |
| `GET` | `/empleados/{id}/contratos` | Lista los contratos del empleado; filtro opcional `vencidos`. |

Valores de `cargo`: `desarrollador`, `analista`, `manager`, `soporte`. Valores de `tipo` de
contrato: `indefinido`, `temporal`, `practicas`. Detalle completo en `docs/spec.md`.

## Estructura del proyecto

```text
.
├── app/
│   ├── main.py              # crea la app, el lifespan (carga de datos) y registra los routers
│   ├── models.py            # modelos Pydantic Empleado, Contrato y enums de cargo y tipo
│   ├── storage.py           # carga y guardado de app/db/empleados.json
│   ├── routers/
│   │   ├── empleados.py     # endpoints de /empleados
│   │   └── contratos.py     # endpoints de /empleados/{id}/contratos
│   └── db/empleados.json    # datos (se crea al primer guardado; no se versiona)
├── tests/                   # conftest.py, test_empleados.py y test_contratos.py
├── docs/
│   ├── enunciado.md         # enunciado, rúbrica y decisiones del humano
│   ├── flujo.md             # guía del proceso, decisiones y registro de ejecución
│   ├── spec.md              # especificación (fuente de verdad)
│   └── tareas.md            # tareas de implementación
├── .claude/                 # subagentes (agents/) y permisos (settings.json)
├── AGENTS.md, CLAUDE.md     # reglas para los agentes
├── pyproject.toml           # dependencias y configuración de mypy y Ruff
└── README.md
```

## Cómo se ha desarrollado

El proyecto se ha construido con agentes de IA siguiendo un flujo guiado por especificación.
`AGENTS.md` (incluido desde `CLAUDE.md`) fija el stack, las carpetas y las reglas; los cuatro
subagentes de `.claude/agents/` tienen cada uno su papel, y `.claude/settings.json` limita sus
permisos (por ejemplo, ninguno puede instalar paquetes). El flujo es arquitecto (spec y tareas) →
tester (tests en rojo) → desarrollador (código hasta verde) → qa-tester (revisión), con revisión
humana entre fases. Las decisiones y el registro de ejecución están en `docs/flujo.md`.

## Repositorio

Enlace: https://github.com/josemanuelvela/directorio-empleados-fastapi
