# Especificación: directorio de empleados y contratos

Fuente de verdad del proyecto. La escribe el arquitecto a partir de `docs/enunciado.md` (incluidas
sus «Decisiones del humano», que se aplican aquí). Cualquier cambio pasa por revisión humana.

## 1. Objetivo

API REST que mantiene el directorio de empleados de una empresa (alta, consulta, listado con
filtros, actualización y baja lógica) y los contratos laborales de cada empleado (registro y
listado con filtro de vencidos). Los datos se guardan en `app/db/empleados.json`: se cargan al
arrancar y se guardan tras cada cambio.

## 2. Stack

El indicado en `AGENTS.md`.

## 3. Modelo de datos

Se separan los modelos de **entrada** (lo que envía el cliente) y de **salida** (lo que devuelve
la API) porque los identificadores, `id_empleado` y `activo` los decide el servidor: si el cliente
los envía, no forman parte del modelo de entrada y se ignoran.

Los campos desconocidos del cuerpo se ignoran (comportamiento por defecto de Pydantic v2). Las
fechas usan formato ISO `AAAA-MM-DD`.

### 3.1. Empleado

**Entrada: `EmpleadoCrear`** (cuerpo de `POST /empleados` y de `PUT /empleados/{id}`)

| Campo | Tipo | Obligatorio | Por defecto | Reglas de validación |
|---|---|---|---|---|
| `nombre` | `str` | Sí | — | Se recortan los espacios de los extremos. Después de recortar: longitud mínima 1 y máxima 100. Debe poder codificarse en UTF-8 (sin sustitutos Unicode sueltos, D35, §6.14); ya lo cumple Pydantic (error `string_unicode`), sin validación añadida. Si no, 422. |
| `email` | `EmailStr` | Sí | — | Email válido según `EmailStr` y codificable en UTF-8 (sin sustitutos sueltos, D35; ya lo cumple `EmailStr`, error `value_error`, sin validación añadida); si no, 422. Se acepta la normalización de `EmailStr` (dominio en minúsculas). No es único. |
| `cargo` | `Cargo` (enum) | Sí | — | Uno de los valores exactos del enum `Cargo`; cualquier otro (incluidas variantes con mayúsculas) da 422. |

**Salida: `Empleado`**

| Campo | Tipo | Obligatorio | Por defecto | Reglas / origen |
|---|---|---|---|---|
| `id` | `int` | Sí | — | Asignado por el servidor: entero autoincremental desde 1, sin reutilizar. |
| `nombre` | `str` | Sí | — | El recibido, ya recortado. |
| `email` | `str` (email) | Sí | — | El recibido, normalizado por `EmailStr`. |
| `cargo` | `Cargo` | Sí | — | El recibido. |
| `activo` | `bool` | Sí | `true` | Todo empleado nuevo empieza con `true`. Solo pasa a `false` con `DELETE`. |

La salida de un empleado **no** incluye sus contratos.

### 3.2. Contrato

**Entrada: `ContratoCrear`** (cuerpo de `POST /empleados/{id}/contratos`)

| Campo | Tipo | Obligatorio | Por defecto | Reglas de validación |
|---|---|---|---|---|
| `fecha_inicio` | `date` | Sí | — | Fecha ISO válida; si no, 422. Puede ser futura. |
| `fecha_fin` | `date \| None` | No | `None` | `None` significa «sin fecha de fin». Si viene informada, debe ser **igual o posterior** a `fecha_inicio`; si no, 422. |
| `salario_anual` | `float` | Sí | — | Estrictamente mayor que 0 (`gt=0`) y **finito** (`allow_inf_nan=False`, D31): `NaN`, `Infinity`, `-Infinity` y los valores que desbordan, como `1e999`, dan 422. Si no se cumple cualquiera de las dos reglas, 422. Se aceptan enteros JSON (`30000`), que se devuelven como número. |
| `tipo` | `TipoContrato` (enum) | Sí | — | Uno de los valores exactos del enum `TipoContrato`; cualquier otro da 422. |

`id_empleado` **no** va en el cuerpo: se toma de la ruta. `id_contrato` tampoco: lo asigna el
servidor.

**Salida: `Contrato`**

| Campo | Tipo | Obligatorio | Por defecto | Reglas / origen |
|---|---|---|---|---|
| `id_contrato` | `int` | Sí | — | Asignado por el servidor: entero autoincremental global (no por empleado) desde 1, sin reutilizar. |
| `id_empleado` | `int` | Sí | — | El `{id}` de la ruta. |
| `fecha_inicio` | `date` | Sí | — | La recibida. |
| `fecha_fin` | `date \| None` | Sí (puede ser `null`) | `null` | La recibida; se devuelve `null` si no se envió. |
| `salario_anual` | `float` | Sí | — | El recibido. |
| `tipo` | `TipoContrato` | Sí | — | El recibido. |

## 4. Enumerados

Ambos son `StrEnum`. Los valores son **exactos, en minúsculas y sin tildes**: «prácticas» se envía
y se devuelve como `practicas`. Cualquier otro valor (incluido `prácticas` con tilde o `Manager`
con mayúscula) da 422.

| Enum | Campo | Valores |
|---|---|---|
| `Cargo` | `cargo` | `desarrollador`, `analista`, `manager`, `soporte` |
| `TipoContrato` | `tipo` | `indefinido`, `temporal`, `practicas` |

## 5. Endpoints

Son exactamente estos siete. El `{id}` de la ruta es el `id` del empleado y se declara como `int`.

| # | Método | Ruta | Parámetros | Respuesta correcta | Errores |
|---|---|---|---|---|---|
| 1 | `POST` | `/empleados` | body: `EmpleadoCrear` | **201**, `Empleado` creado (`activo=true`) | **422** body inválido |
| 2 | `GET` | `/empleados` | query: `cargo: Cargo \| None`, `activo: bool \| None` | **200**, lista de `Empleado` ordenada por `id` | **422** `cargo` fuera del enum o `activo` no booleano |
| 3 | `GET` | `/empleados/{id}` | path: `id: int` | **200**, `Empleado` | **404** `"Empleado no encontrado"`; **422** `id` no numérico |
| 4 | `PUT` | `/empleados/{id}` | path: `id: int`; body: `EmpleadoCrear` | **200**, `Empleado` actualizado | **404** `"Empleado no encontrado"`; **422** body inválido o `id` no numérico |
| 5 | `DELETE` | `/empleados/{id}` | path: `id: int` | **200**, `Empleado` con `activo=false` | **404** `"Empleado no encontrado"`; **422** `id` no numérico |
| 6 | `POST` | `/empleados/{id}/contratos` | path: `id: int`; body: `ContratoCrear` | **201**, `Contrato` creado | **404** `"Empleado no encontrado"`; **409** `"El empleado está dado de baja"`; **422** body inválido o `id` no numérico |
| 7 | `GET` | `/empleados/{id}/contratos` | path: `id: int`; query: `vencidos: bool \| None` | **200**, lista de `Contrato` del empleado ordenada por `id_contrato` | **404** `"Empleado no encontrado"`; **422** `vencidos` no booleano o `id` no numérico |

Formato de los errores:

- **404** y **409**: `{"detail": "<mensaje exacto>"}`, lanzados con `HTTPException`.
- **422**: el cuerpo por defecto de FastAPI (`{"detail": [...]}`), con las únicas adaptaciones de
  §6.14 para los valores no finitos (D32) y las cadenas no codificables en UTF-8 (D35). Los tests
  comprueban el código y, solo en CA-58, CA-59 y CA-68 a CA-73, la forma de `detail`.

Los listados devuelven una **lista JSON directa** (`[...]`), sin envoltorio ni paginación.

Los endpoints 1 a 5 van en `app/routers/empleados.py` y los 6 y 7 en `app/routers/contratos.py`.

## 6. Reglas de negocio

1. **Identificadores.** Los asigna el servidor. El siguiente `id` de empleado es el máximo de los
   existentes + 1 (o 1 si no hay ninguno); igual para `id_contrato`, con un contador global para
   todos los empleados. Como nunca se borra físicamente nada, esto equivale a «no reutilizar ids» y
   continúa correctamente tras reiniciar la app.
2. **Alta.** Todo empleado nuevo tiene `activo=true`. Si el cliente envía `id` o `activo`, se
   ignoran. Pueden existir varios empleados con el mismo email.
3. **Filtros de `GET /empleados`.** `cargo` y `activo` son opcionales. Si vienen los dos se
   combinan con **Y**. Sin filtros se listan **todos**, incluidos los dados de baja.
4. **Actualización (`PUT`).** Sustitución completa de `nombre`, `email` y `cargo` con el mismo
   modelo que el alta (los tres obligatorios). **No cambia `id` ni `activo`**, aunque vengan en el
   cuerpo. Se permite sobre un empleado dado de baja, que sigue dado de baja.
5. **Baja lógica (`DELETE`).** Pone `activo=false` y devuelve el empleado. Es idempotente: repetirla
   devuelve 200 igual. No borra nada ni modifica sus contratos.
6. **Asociación de contratos.** Un contrato se registra siempre a través de la ruta del empleado:
   su `id_empleado` es el `{id}` de la ruta. Si el empleado no existe, 404; si existe pero está
   dado de baja (`activo=false`), 409 `"El empleado está dado de baja"`. Se permiten contratos
   solapados en el tiempo y `fecha_inicio` futura.
7. **Orden de comprobaciones en `POST /empleados/{id}/contratos`.** Primero la validación de
   FastAPI (ruta y cuerpo: 422), después la existencia del empleado (404) y por último si está de
   baja (409).
8. **Vencido.** Un contrato está vencido si tiene `fecha_fin` y `fecha_fin < date.today()`, donde
   el día de hoy se obtiene con `hoy()` (§6.15). Un
   contrato que termina hoy sigue vigente hoy; uno sin `fecha_fin` nunca vence.
9. **Filtro `vencidos`.** Opcional. Sin parámetro: todos los contratos del empleado;
   `vencidos=true`: solo los vencidos; `vencidos=false`: solo los no vencidos.
10. **Contratos de empleados dados de baja.** `GET /empleados/{id}/contratos` funciona también con
    empleados dados de baja. Un empleado sin contratos devuelve 200 con `[]`.
11. **Ids de ruta.** Un id no numérico (`/empleados/abc`) da 422 (FastAPI). Un número que no existe,
    incluidos `0` y negativos, da 404.
12. **Persistencia.**
    - Un único fichero `app/db/empleados.json` con la forma `{"empleados": [...], "contratos": [...]}`.
    - `cargar()` se ejecuta en el lifespan al arrancar. Si el fichero **no existe**, los almacenes
      quedan vacíos y no se crea el fichero. Si existe pero **está corrupto** (no es JSON válido, no
      es un objeto con las claves `empleados` y `contratos` como listas, o algún elemento no cumple
      el modelo de salida), `cargar()` lanza `ValueError` con un mensaje que empieza por
      `"Fichero de datos corrupto"` e incluye la ruta, y **no modifica el fichero**.
    - `guardar()` se llama tras cada operación que cambia datos (`POST` y `PUT` de empleados,
      `DELETE`, `POST` de contratos). Crea la carpeta `app/db/` si no existe y escribe el fichero
      completo de forma **atómica** (§6.13, D30) en UTF-8, con `indent=2` y `ensure_ascii=False`,
      serializando con `model_dump(mode="json")` (fechas ISO, `fecha_fin` sin valor como `null`).
    - Las operaciones de solo lectura (`GET`) no escriben el fichero.
    - Un contrato guardado con `salario_anual` no finito (por ejemplo, `NaN` escrito a mano en el
      fichero) no cumple el modelo de salida: el fichero se considera corrupto (D31).
13. **Concurrencia y guardado atómico (D30).** Ninguna combinación de peticiones simultáneas puede
    corromper `empleados.json` ni repetir ids.
    - `app/storage.py` define un cerrojo de módulo, `cerrojo = threading.Lock()`.
    - Cada operación de escritura (`POST /empleados`, `PUT /empleados/{id}`,
      `DELETE /empleados/{id}` y `POST /empleados/{id}/contratos`) ejecuta **dentro de
      `with storage.cerrojo:`** todo su trabajo sobre los datos: la búsqueda del empleado (y, por
      tanto, el 404 o el 409), el cálculo del siguiente id, el cambio en memoria y la llamada a
      `storage.guardar()`. Así dos altas simultáneas no pueden calcular el mismo id, y un `DELETE`
      no puede colarse entre la comprobación de `activo` y el registro de un contrato.
    - `guardar()` **no** adquiere el cerrojo (lo tiene ya quien la llama; `threading.Lock` no es
      reentrante). `cargar()` tampoco: solo se ejecuta al arrancar.
    - Los endpoints siguen siendo funciones síncronas (`def`), que FastAPI ejecuta en hilos; por eso
      el cerrojo es de `threading`. Las lecturas (`GET`) no necesitan el cerrojo.
    - **Guardado atómico**: `guardar()` escribe el JSON completo en un **fichero temporal de la misma
      carpeta** que `RUTA_DATOS` (nombre libre, distinto de `RUTA_DATOS`; por ejemplo, con
      `tempfile.NamedTemporaryFile(dir=RUTA_DATOS.parent, delete=False)`), lo cierra y lo sustituye
      por `RUTA_DATOS` con `os.replace(temporal, RUTA_DATOS)`. Si algo falla antes de la sustitución,
      borra el temporal y relanza la excepción: `RUTA_DATOS` queda con su contenido anterior y en la
      carpeta no quedan temporales. Sin dependencias nuevas (solo biblioteca estándar).
    - **Reintento ante `PermissionError` (D34).** En Windows, `os.replace` puede fallar con
      `PermissionError` si otro proceso (antivirus, indexador) tiene el fichero abierto un instante.
      Por eso `guardar()` hace la sustitución así:
      - Llama a `os.replace(temporal, RUTA_DATOS)` hasta **5 veces en total**
        (`INTENTOS_REEMPLAZO = 5`, constante de módulo), siempre con el **mismo** temporal (no lo
        vuelve a escribir).
      - Solo reintenta si la excepción es `PermissionError`. Entre un intento fallido y el siguiente
        llama a `pausa(0.05 * n)`, donde `n` es el número del intento que acaba de fallar (1 a 4):
        pausas de 0,05, 0,10, 0,15 y 0,20 segundos (como mucho 0,5 s en total). Tras el quinto
        intento fallido **no** hay pausa.
      - Si el quinto intento también lanza `PermissionError`, borra el temporal y relanza **esa**
        excepción (la del último intento). Se aplica N-10: el cambio en memoria no se deshace, la
        excepción se propaga y la API responde **500**. `RUTA_DATOS` conserva su contenido anterior.
      - Cualquier otra excepción de `os.replace` (otro `OSError`, como `FileNotFoundError` o un
        `OSError` genérico) no se reintenta: borra el temporal y se relanza en el primer intento,
        sin pausa.
      - `pausa(segundos: float) -> None` es una función pública de `app/storage.py` que solo llama a
        `time.sleep(segundos)`. `guardar()` la invoca por su nombre de módulo en cada uso (búsqueda
        global en tiempo de ejecución), de modo que los tests la sustituyen sin esperar (§7).
      - La pausa ocurre dentro del cerrojo (quien llama a `guardar()` lo tiene): las demás escrituras
        esperan, como mucho, esos 0,5 s. Las lecturas no se ven afectadas.
      - Sin dependencias nuevas (solo `os` y `time` de la biblioteca estándar).
14. **Valores no finitos y cadenas no representables en la entrada (D31, D32, D35).** Ninguna
    entrada del cliente puede provocar un **500**.
    - `salario_anual` debe ser finito (§3.2): `NaN`, `Infinity`, `-Infinity` o `1e999` dan 422.
    - Un `NaN` o un infinito en **cualquier** campo del cuerpo (también en campos de texto, enum o
      fecha, y también cuando el error es por otro motivo, como un campo que falta) da **422**.
    - Como el JSON estándar no admite `NaN` ni `Infinity`, la app registra en `app/main.py` un
      manejador de `RequestValidationError` que devuelve **422** con el formato habitual
      `{"detail": [...]}` (cada error con `type`, `loc`, `msg` e `input`, como FastAPI), pero
      sustituyendo, de forma recursiva en cualquier parte de los errores (también dentro de
      diccionarios y listas de `input`), cada `float` no finito por su texto: `NaN` → `"NaN"`,
      infinito positivo → `"Infinity"`, infinito negativo → `"-Infinity"`. El resto del contenido no
      cambia. La respuesta es JSON estándar.
    - **Sustitutos Unicode sueltos (D35).** El JSON admite el escape `\ud800` (un sustituto, o
      *surrogate*, sin pareja), que Python convierte en una cadena que **no se puede codificar en
      UTF-8**. Un sustituto suelto en **cualquier** campo de texto del cuerpo (`nombre`, `email`,
      `cargo`, `tipo`, también fechas o claves del objeto) da **422** con el formato habitual de
      `detail`, nunca 500, y **no se guarda nada**: ni cambia la memoria ni se escribe el fichero.
      - `nombre` y `email` rechazan las cadenas no codificables en UTF-8 en la propia validación del
        modelo `EmpleadoCrear` (§3.1), con un error cuyo `loc` es `["body", "nombre"]` o
        `["body", "email"]`. Ya lo cumplen Pydantic en `nombre` (error `string_unicode`, también
        con `"Ana\ud800"`) y `EmailStr` en `email` (error `value_error`), comprobado por el humano
        (N-22): **no se añade ninguna validación al modelo**. El tipo y el mensaje del error no se
        fijan; sí el código y el `loc`. Así el valor nunca llega a la memoria ni al fichero. El
        único 500 actual se produce en el manejador del 422, al serializar el `input` del error, y
        lo corrige la sustitución descrita más abajo.
      - `cargo`, `tipo` y las fechas ya los rechaza su propia validación (enum o fecha).
      - Un **par** de sustitutos válido (por ejemplo, `😀`) no es un sustituto suelto: el
        JSON lo convierte en un carácter normal (😀) y se acepta.
      - El mismo manejador de `RequestValidationError` sustituye además, de forma recursiva en
        cualquier parte de los errores (`input`, `msg`, `ctx`, elementos de listas y también
        **claves** de diccionarios), cada `str` que no se pueda codificar en UTF-8 por
        `valor.encode("utf-8", "backslashreplace").decode("utf-8")`: cada sustituto suelto pasa a
        ser el texto de 6 caracteres `\ud800` (barra invertida, `u` y los 4 dígitos hexadecimales en
        minúsculas), y el resto de la cadena no cambia. Las cadenas que sí se codifican no cambian.
        Por ejemplo, el `input` `"Ana\ud800"` se devuelve en el JSON como `"Ana\\ud800"`.
      - Sin dependencias nuevas.
15. **Día de hoy sustituible (D33).** `app/routers/contratos.py` define la función pública
    `hoy() -> date`, que devuelve `date.today()`. `GET /empleados/{id}/contratos` obtiene el día de
    hoy llamando a `hoy()` en cada petición (nunca `date.today()` directamente ni un valor calculado
    al importar), de modo que los tests pueden fijar el día sustituyendo esa función.

## 7. Contrato para los tests

Lo que el tester necesita para aislar cada test:

- La app se importa como `from app.main import app`, y el almacenamiento como
  `from app import storage`.
- `app/storage.py` define `RUTA_DATOS`, la ruta de `app/db/empleados.json`, calculada con
  `Path(__file__)`:

  ```python
  RUTA_DATOS = Path(__file__).resolve().parent / "db" / "empleados.json"
  ```

  `cargar()` y `guardar()` leen la variable de módulo `RUTA_DATOS` **en cada llamada** (nunca la
  copian como valor por defecto de un parámetro ni en otra variable), así que los tests la cambian
  por un fichero temporal con:

  ```python
  monkeypatch.setattr(storage, "RUTA_DATOS", tmp_path / "empleados.json")
  ```

  Conviene hacerlo en una fixture `autouse` de `tests/conftest.py`, para que **ningún** test escriba
  en el fichero real.
- El fichero tiene la forma `{"empleados": [...], "contratos": [...]}`; cada elemento es el JSON de
  salida del modelo correspondiente (`Empleado` o `Contrato`). Un test puede preparar datos
  escribiendo ese fichero en `tmp_path` antes de abrir el cliente.
- `app/storage.py` define los dos almacenes en memoria, `empleados: list[Empleado]` y
  `contratos: list[Contrato]`. `cargar()` los **vacía y rellena en el sitio** (sin reasignarlos);
  `guardar()` los escribe en `RUTA_DATOS`. Los datos se cargan en el lifespan de la app y se
  guardan con `guardar()` tras cada cambio.
- Los tests usan `with TestClient(app) as client:`; sin `with` no se ejecuta el lifespan ni, por
  tanto, `cargar()`. Como `cargar()` vacía los almacenes, cada test que abre su propio cliente con
  un `RUTA_DATOS` temporal nuevo empieza sin datos.
- Un fichero corrupto hace que la entrada en `with TestClient(app)` lance `ValueError`
  (`pytest.raises(ValueError)`).
- Los tests usan emails en minúsculas con dominio realista (por ejemplo, `ana@empresa.com`) y, para
  el filtro de vencidos, fechas fijas lejanas (`2000-…` vencido, `2999-…` vigente).
- **Día de hoy fijo (D33).** Para probar la frontera de «vencido», los tests sustituyen la función
  `hoy()` del router de contratos:

  ```python
  from app.routers import contratos as rutas_contratos

  monkeypatch.setattr(rutas_contratos, "hoy", lambda: date(2030, 6, 15))
  ```
- **Exclusión mutua (D30).** `app/storage.py` define `cerrojo = threading.Lock()`. Los routers usan
  `storage.cerrojo` y llaman a `storage.guardar()` **a través del módulo** (nunca
  `from app.storage import guardar` ni `cerrojo`), así que un test puede sustituir
  `storage.guardar` por un espía con `monkeypatch.setattr(storage, "guardar", espia)` y comprobar
  dentro de él `storage.cerrojo.locked()`.
- **Guardado atómico (D30).** `app/storage.py` hace `import os` y sustituye el fichero llamando a
  `os.replace(...)`, así que un test puede espiarlo o hacerlo fallar con
  `monkeypatch.setattr(storage.os, "replace", ...)`. Los argumentos pueden ser `str` o `Path`.
  Para un sustituto que falla unas veces y después funciona, el test guarda antes el original
  (`original = os.replace`) y lo llama desde el sustituto.
- **Pausa sustituible del reintento (D34).** `app/storage.py` define la función pública
  `pausa(segundos: float) -> None` (llama a `time.sleep`), y `guardar()` la llama por su nombre en
  cada reintento. Los tests la sustituyen por una función que anota los segundos y no espera:

  ```python
  pausas: list[float] = []
  monkeypatch.setattr(storage, "pausa", pausas.append)
  ```

  No se sustituye `time.sleep` (sería global para todo el proceso, también para el `TestClient`).
  Los tests que no provocan reintentos no necesitan sustituirla. Los valores se comparan con
  `pytest.approx`.
- **Respuesta 500 (D34, N-10).** Para ver el código 500 en lugar de la excepción propagada, el test
  abre el cliente con `with TestClient(app, raise_server_exceptions=False) as client:`. Solo se
  comprueba el código, no el cuerpo.
- **Concurrencia.** Los tests de concurrencia lanzan las peticiones desde varios hilos con el mismo
  cliente (`concurrent.futures.ThreadPoolExecutor`), dentro de un único `with TestClient(app)`.
- **Cuerpos con `NaN` o infinitos (D31, D32).** `httpx` puede negarse a serializar `NaN` con
  `json=`, así que esos tests envían el cuerpo como texto:
  `client.post(url, content='{"salario_anual": NaN, ...}', headers={"Content-Type": "application/json"})`.
  Para comprobar que la respuesta es JSON estándar, la parsean con
  `json.loads(respuesta.text, parse_constant=...)`, donde `parse_constant` lanza una excepción.
- **Cuerpos con sustitutos Unicode sueltos (D35).** El cuerpo se envía como **bytes** JSON que
  contienen el escape literal `\ud800` (seis caracteres ASCII: barra invertida, `u`, `d`, `8`, `0`,
  `0`), nunca con `json=`:

  ```python
  cuerpo = rb'{"nombre": "Ana", "email": "ana@empresa.com", "cargo": "\ud800"}'
  respuesta = client.post(
      "/empleados", content=cuerpo, headers={"Content-Type": "application/json"}
  )
  ```

  Alternativa equivalente: `json.dumps({"cargo": "\ud800", ...}).encode("ascii")` (con
  `ensure_ascii=True`, el valor por defecto, `json.dumps` escribe el sustituto como `\ud800`).
  - Estos tests abren el cliente con `with TestClient(app, raise_server_exceptions=False) as client:`,
    para que, antes de la corrección, el fallo sea una aserción sobre el código (500 en lugar de
    422) y no una excepción propagada.
  - «Respuesta JSON estándar» significa: `datos = json.loads(respuesta.content.decode("utf-8"),
    parse_constant=...)` no falla (con `parse_constant` que lanza una excepción), `datos["detail"]`
    es una lista no vacía cuyos elementos tienen `type`, `loc`, `msg` e `input`, y **todas** las
    cadenas de `datos` (valores y claves, recorridas de forma recursiva) se pueden codificar en
    UTF-8 con `.encode("utf-8")`. Esta última comprobación detecta una respuesta que reenvíe el
    escape `\ud800` como JSON, que al parsearse volvería a ser un sustituto suelto.
  - En Python, el `input` esperado se escribe con cadena *raw*: `r"\ud800"` (6 caracteres) o
    `r"Ana\ud800"`.
  - «No se guarda nada» se comprueba por HTTP (`GET`) y en el fichero: si `RUTA_DATOS` no existía,
    sigue sin existir; si existía, su contenido es byte a byte el anterior.

## 8. Criterios de aceptación

Salvo que se indique otra cosa, cada criterio parte de un `RUTA_DATOS` temporal vacío (fichero
inexistente) y un cliente abierto con `with TestClient(app) as client:`. «Empleado válido» es, por
ejemplo, `{"nombre": "Ana López", "email": "ana@empresa.com", "cargo": "desarrollador"}`. «Contrato
válido» es, por ejemplo, `{"fecha_inicio": "2024-01-01", "fecha_fin": "2024-12-31",
"salario_anual": 30000.0, "tipo": "temporal"}`.

### Alta de empleados

- **CA-01** (prueba obligatoria: alta correcta). `POST /empleados` con un empleado válido → **201** y
  JSON `{"id": 1, "nombre": "Ana López", "email": "ana@empresa.com", "cargo": "desarrollador", "activo": true}`.
- **CA-02**. Dos altas válidas seguidas → la segunda devuelve **201** con `id` = 2.
- **CA-03** (prueba obligatoria: validación rechazada). `POST /empleados` con `email`
  `"no-es-un-email"` → **422**; después, `GET /empleados` devuelve `[]`.
- **CA-04**. `POST /empleados` con `cargo` `"director"` → **422**. Con `cargo` `"Manager"` → **422**.
- **CA-05**. `POST /empleados` con `nombre` `""` → **422**; con `nombre` `"   "` → **422**.
- **CA-06**. `POST /empleados` con `nombre` de 101 caracteres → **422**; con 100 caracteres →
  **201**; con `"  Ana  "` → **201** y `nombre` = `"Ana"`.
- **CA-07**. `POST /empleados` sin `email` (o sin `nombre`, o sin `cargo`) → **422**.
- **CA-08**. `POST /empleados` con un empleado válido más `"id": 99` y `"activo": false` → **201**,
  `id` = 1 y `activo` = `true`.
- **CA-09**. Dos altas válidas con el mismo `email` → ambas **201**, con `id` 1 y 2.
- **CA-10**. Se aceptan los cuatro cargos: altas con `cargo` `desarrollador`, `analista`, `manager`
  y `soporte` → **201** cada una, con el `cargo` devuelto igual al enviado.

### Listado de empleados

- **CA-11**. `GET /empleados` sin datos → **200** y `[]`.
- **CA-12**. Con tres empleados (ids 1, 2, 3) y el 2 dado de baja, `GET /empleados` → **200** y una
  lista de 3 elementos con `id` en orden `[1, 2, 3]`, incluido el dado de baja.
- **CA-13** (prueba obligatoria: listado con filtros). Con empleados de cargos `desarrollador`,
  `analista` y `analista`, `GET /empleados?cargo=analista` → **200** y solo los 2 analistas (todos
  con `cargo` = `"analista"`).
- **CA-14**. Con 3 empleados y el 2 dado de baja: `GET /empleados?activo=false` → **200** y solo el
  empleado 2; `GET /empleados?activo=true` → **200** y solo los empleados 1 y 3.
- **CA-15**. Con un analista activo (id 1), un analista dado de baja (id 2) y un desarrollador activo
  (id 3), `GET /empleados?cargo=analista&activo=true` → **200** y solo el empleado 1.
- **CA-16**. `GET /empleados?cargo=director` → **422**. `GET /empleados?activo=quizas` → **422**.

### Detalle de empleado

- **CA-17**. Tras dar de alta un empleado, `GET /empleados/1` → **200** con los mismos campos que
  devolvió el alta y sin clave `contratos`.
- **CA-18**. `GET /empleados/999` → **404** y `{"detail": "Empleado no encontrado"}`. Igual con
  `GET /empleados/0` y `GET /empleados/-1`.
- **CA-19**. `GET /empleados/abc` → **422**.

### Actualización de empleado

- **CA-20**. Con el empleado 1 dado de alta, `PUT /empleados/1` con
  `{"nombre": "Ana María", "email": "ana.maria@empresa.com", "cargo": "manager"}` → **200** con esos
  valores, `id` = 1 y `activo` = `true`; un `GET /empleados/1` posterior devuelve lo mismo.
- **CA-21**. Con el empleado 1 dado de baja, `PUT /empleados/1` con datos válidos → **200**, datos
  actualizados y `activo` = `false`.
- **CA-22**. Con el empleado 1 activo, `PUT /empleados/1` con datos válidos más `"id": 50` y
  `"activo": false` → **200**, `id` = 1 y `activo` = `true`.
- **CA-23**. `PUT /empleados/999` con datos válidos → **404** y
  `{"detail": "Empleado no encontrado"}`.
- **CA-24**. Con el empleado 1 dado de alta, `PUT /empleados/1` sin `cargo` → **422**; con `email`
  `"no-es-un-email"` → **422**; en ambos casos un `GET /empleados/1` posterior devuelve los datos
  originales.

### Baja lógica

- **CA-25**. Con el empleado 1 activo, `DELETE /empleados/1` → **200** con `activo` = `false`;
  `GET /empleados/1` devuelve `activo` = `false`.
- **CA-26**. Repetir `DELETE /empleados/1` sobre el empleado ya dado de baja → **200** con
  `activo` = `false`.
- **CA-27**. `DELETE /empleados/999` → **404** y `{"detail": "Empleado no encontrado"}`.
- **CA-28**. Con el empleado 1 con un contrato registrado, `DELETE /empleados/1` y después
  `GET /empleados/1/contratos` → **200** con el contrato sin cambios.

### Registro de contratos

- **CA-29** (prueba obligatoria: registro de contrato). Con el empleado 1 activo,
  `POST /empleados/1/contratos` con un contrato válido → **201** y JSON
  `{"id_contrato": 1, "id_empleado": 1, "fecha_inicio": "2024-01-01", "fecha_fin": "2024-12-31", "salario_anual": 30000.0, "tipo": "temporal"}`;
  `GET /empleados/1/contratos` lo incluye.
- **CA-30**. `POST /empleados/1/contratos` sin `fecha_fin` y con `tipo` `"indefinido"` → **201** y
  `fecha_fin` = `null`.
- **CA-31**. Con `fecha_fin` igual a `fecha_inicio` (`"2024-01-01"`) → **201**. Con `fecha_inicio`
  `"2024-06-01"` y `fecha_fin` `"2024-01-01"` → **422**.
- **CA-32**. Con `salario_anual` `0` → **422**; con `-1000` → **422**.
- **CA-33**. Con `tipo` `"practicas"` → **201** y `tipo` = `"practicas"`. Con `tipo` `"prácticas"`
  → **422**; con `"fijo"` → **422**.
- **CA-34**. Con los empleados 1 y 2 activos: contrato para el 1 → `id_contrato` = 1; contrato para
  el 2 → `id_contrato` = 2, `id_empleado` = 2; otro para el 1 → `id_contrato` = 3.
- **CA-35**. Con el empleado 1 activo, `POST /empleados/1/contratos` con un contrato válido más
  `"id_contrato": 77` e `"id_empleado": 5` → **201**, `id_contrato` = 1 e `id_empleado` = 1.
- **CA-36**. `POST /empleados/999/contratos` con un contrato válido → **404** y
  `{"detail": "Empleado no encontrado"}`.
- **CA-37**. Con el empleado 1 dado de baja, `POST /empleados/1/contratos` con un contrato válido →
  **409** y `{"detail": "El empleado está dado de baja"}`; `GET /empleados/1/contratos` → `[]`.
- **CA-38**. `POST /empleados/1/contratos` sin `fecha_inicio` (o sin `salario_anual`, o sin `tipo`)
  → **422**. Con `fecha_inicio` `"2024-13-01"` → **422**.
- **CA-39**. Con `fecha_inicio` `"2999-01-01"` y sin `fecha_fin` → **201**.

### Listado de contratos

Datos de partida para CA-40 a CA-42: empleado 1 activo con tres contratos, en este orden:
A (`fecha_fin` `"2000-12-31"`, vencido), B (`fecha_fin` `"2999-12-31"`, vigente) y C (sin
`fecha_fin`), todos con `fecha_inicio` `"2000-01-01"`; y empleado 2 activo con un contrato D
(`fecha_fin` `"2000-06-30"`).

- **CA-40**. `GET /empleados/1/contratos` → **200** y los contratos A, B y C (`id_contrato` en orden
  `[1, 2, 3]`), todos con `id_empleado` = 1; no aparece D.
- **CA-41**. `GET /empleados/1/contratos?vencidos=true` → **200** y solo el contrato A.
- **CA-42**. `GET /empleados/1/contratos?vencidos=false` → **200** y solo los contratos B y C.
- **CA-43**. Con el empleado 1 sin contratos, `GET /empleados/1/contratos` → **200** y `[]`.
- **CA-44**. `GET /empleados/999/contratos` → **404** y `{"detail": "Empleado no encontrado"}`.
- **CA-45**. Con el empleado 1 con un contrato y después dado de baja, `GET /empleados/1/contratos`
  → **200** con ese contrato.
- **CA-46**. `GET /empleados/1/contratos?vencidos=quizas` → **422**.

### Persistencia

- **CA-47**. Tras `POST /empleados` válido, el fichero `RUTA_DATOS` existe y su JSON es
  `{"empleados": [<el empleado devuelto>], "contratos": []}`. Tras `POST /empleados/1/contratos`
  válido, `contratos` contiene el contrato devuelto, con fechas ISO (`fecha_fin` `null` si no se
  envió).
- **CA-48**. Tras `PUT /empleados/1` y tras `DELETE /empleados/1`, el empleado guardado en el
  fichero refleja el cambio (datos nuevos; `activo` = `false`).
- **CA-49**. Datos que sobreviven a un reinicio: con un cliente se dan de alta 2 empleados y un
  contrato; se cierra; con un **segundo** `with TestClient(app)` sobre el mismo `RUTA_DATOS`,
  `GET /empleados` devuelve los 2 empleados, `GET /empleados/1/contratos` el contrato, y una nueva
  alta recibe `id` = 3.
- **CA-50**. Con `RUTA_DATOS` inexistente, abrir el cliente y hacer `GET /empleados` → **200** y
  `[]`, y el fichero sigue sin existir.
- **CA-51**. Con `RUTA_DATOS` con contenido `"esto no es json"`, entrar en `with TestClient(app)`
  lanza `ValueError`, y el contenido del fichero sigue siendo `"esto no es json"`.
- **CA-52**. Con un fichero previo con empleados de `id` 1 y 5 y un contrato con `id_contrato` 4
  (del empleado 1, activo): `POST /empleados` válido → `id` = 6; `POST /empleados/1/contratos`
  válido → `id_contrato` = 5.

### Concurrencia y guardado atómico (D30)

- **CA-53**. 20 `POST /empleados` válidos lanzados a la vez desde 20 hilos → todos **201**; los `id`
  devueltos son exactamente `{1, 2, …, 20}`, sin repetidos. Después, `GET /empleados` → **200** con
  20 empleados e `id` en orden `[1, …, 20]`, y el fichero `RUTA_DATOS` es JSON válido con 20
  empleados.
- **CA-54**. Con el empleado 1 activo, 20 `POST /empleados/1/contratos` válidos lanzados a la vez
  desde 20 hilos → todos **201**; los `id_contrato` son exactamente `{1, 2, …, 20}`. Después,
  `GET /empleados/1/contratos` → 20 contratos, y el fichero es JSON válido con 20 contratos.
- **CA-55**. Exclusión mutua: con `storage.guardar` sustituido por un espía que anota
  `storage.cerrojo.locked()` y llama al `guardar` original, se hacen `POST /empleados` (**201**),
  `PUT /empleados/1` (**200**), `POST /empleados/1/contratos` (**201**) y `DELETE /empleados/1`
  (**200**) → el espía se ha llamado 4 veces y las 4 con el cerrojo adquirido (`True`). Al terminar,
  `storage.cerrojo.locked()` es `False`.
- **CA-56**. Guardado atómico: con `storage.os.replace` sustituido por un espía que anota sus
  argumentos y llama al original, `POST /empleados` válido → **201**; el espía se ha llamado una
  vez, con destino igual a `RUTA_DATOS` y origen distinto de `RUTA_DATOS` y en su misma carpeta.
  Después, la carpeta de `RUTA_DATOS` contiene solo `empleados.json`.
- **CA-57**. Fallo durante el guardado: tras un `POST /empleados` válido (el fichero queda con 1
  empleado), se sustituye `storage.os.replace` por una función que lanza `OSError` y se hace un
  segundo `POST /empleados` válido → el `TestClient` (que por defecto relanza las excepciones del
  servidor) propaga `OSError`; el contenido de `RUTA_DATOS` es
  byte a byte el anterior (1 empleado) y la carpeta contiene solo `empleados.json`.

### Valores no finitos en la entrada (D31, D32)

Estos cuerpos se envían como texto (§7), porque `NaN` e `Infinity` no son JSON estándar.

- **CA-58**. Con el empleado 1 activo, `POST /empleados/1/contratos` con un contrato válido salvo
  `salario_anual` igual a `NaN`, `Infinity`, `-Infinity` y `1e999` (cuatro peticiones) → **422**
  cada una. Cada respuesta es JSON estándar y su `detail` es una lista con un error cuyo `loc` es
  `["body", "salario_anual"]`; en el caso `NaN`, su `input` es `"NaN"`, y en los casos `Infinity`
  y `1e999`, `"Infinity"`. Después, `GET /empleados/1/contratos` → `[]`.
- **CA-59**. Ninguna de estas peticiones da 500: todas → **422**, con respuesta JSON estándar y
  `detail` una lista no vacía cuyos elementos tienen `type`, `loc`, `msg` e `input`:
  - `POST /empleados` con `{"nombre": NaN, "email": "ana@empresa.com", "cargo": "analista"}` (el
    error con `loc` `["body", "nombre"]` tiene `input` = `"NaN"`);
  - `POST /empleados` con `{"nombre": "Ana", "email": Infinity, "cargo": -Infinity}`;
  - `POST /empleados` con `{"nombre": NaN}` (faltan campos; el `input` de esos errores es
    `{"nombre": "NaN"}`);
  - con el empleado 1 dado de alta, `PUT /empleados/1` con
    `{"nombre": "Ana", "email": "ana@empresa.com", "cargo": NaN}`;
  - con el empleado 1 activo, `POST /empleados/1/contratos` con un contrato válido salvo
    `"fecha_inicio": NaN`; salvo `"fecha_fin": Infinity`; y salvo `"tipo": -Infinity`.
- **CA-60**. Dos casos, cada uno con un fichero previo `app/db/empleados.json` válido salvo un
  contrato cuyo `salario_anual` está escrito en el fichero como:
  - `NaN`;
  - `Infinity`.

  En los dos casos, entrar en `with TestClient(app)` lanza `ValueError` y el contenido del fichero
  no cambia. (Motivo de los dos casos: antes de T-12 el `NaN` ya se rechaza por `gt=0`, pero
  `Infinity` se carga sin error; solo este segundo caso falla hasta que se exige un valor finito.)

### Frontera de «vencido» con el día fijado (D33)

Datos de partida para CA-61 y CA-62: empleado 1 activo con cuatro contratos, todos con
`fecha_inicio` `"2030-01-01"`, en este orden: A (`fecha_fin` `"2030-06-15"`), B (`fecha_fin`
`"2030-06-14"`), C (`fecha_fin` `"2030-06-16"`) y D (sin `fecha_fin`). El día de hoy se fija
sustituyendo `hoy()` (§7), sin depender de la fecha real.

- **CA-61**. Con `hoy()` fijado a `2030-06-15`: `GET /empleados/1/contratos?vencidos=true` →
  **200** y solo B (terminó ayer); `?vencidos=false` → **200** y A (termina hoy), C y D, en ese
  orden; sin parámetro → los cuatro.
- **CA-62**. Con `hoy()` fijado a `2030-06-17`: `?vencidos=true` → **200** y A, B y C;
  `?vencidos=false` → **200** y solo D.

### Reintento del guardado ante `PermissionError` (D34)

En CA-63 a CA-67, `storage.pausa` se sustituye por `pausas.append` (§7), de modo que ningún test
espera de verdad, y `storage.os.replace` por un sustituto que anota cada llamada (origen y
destino). «Fichero previo» significa: se hace antes un `POST /empleados` válido con el
`os.replace` original (el fichero queda con 1 empleado) y se guarda su contenido en bytes. Al final
de cada criterio, la carpeta de `RUTA_DATOS` contiene solo `empleados.json`.

- **CA-63**. Fallo transitorio: el sustituto lanza `PermissionError` en las 2 primeras llamadas y en
  la tercera llama al `os.replace` original. `POST /empleados` válido → **201**. El sustituto se ha
  llamado **3** veces, todas con el mismo origen (distinto de `RUTA_DATOS` y en su misma carpeta) y
  con destino `RUTA_DATOS`; `pausas` == `[0.05, 0.10]` (con `pytest.approx`); el fichero contiene
  `{"empleados": [<el empleado devuelto>], "contratos": []}`.
- **CA-64**. Éxito en el último intento: el sustituto lanza `PermissionError` en las 4 primeras
  llamadas y en la quinta llama al original. `POST /empleados` válido → **201**; el sustituto se ha
  llamado **5** veces; `pausas` == `[0.05, 0.10, 0.15, 0.20]` (con `pytest.approx`, estrictamente
  creciente); el fichero contiene el empleado devuelto.
- **CA-65**. Fallo persistente: con un fichero previo, el sustituto lanza siempre `PermissionError`.
  Un segundo `POST /empleados` válido → el `TestClient` (por defecto) propaga `PermissionError`; el
  sustituto se ha llamado **5** veces; `pausas` == `[0.05, 0.10, 0.15, 0.20]` (4 pausas, ninguna tras
  el último intento); el contenido de `RUTA_DATOS` es byte a byte el previo.
- **CA-66**. Respuesta 500: igual que CA-65 pero con el cliente abierto con
  `raise_server_exceptions=False` (§7) → el segundo `POST /empleados` responde **500**; el sustituto
  se ha llamado **5** veces y el contenido de `RUTA_DATOS` es byte a byte el previo.
- **CA-67**. Otro `OSError` no se reintenta: con un fichero previo, el sustituto lanza siempre
  `OSError("disco lleno")` (no `PermissionError`). Un segundo `POST /empleados` válido → el
  `TestClient` propaga `OSError`; el sustituto se ha llamado **1** sola vez; `pausas` == `[]`; el
  contenido de `RUTA_DATOS` es byte a byte el previo.

### Sustitutos Unicode sueltos en la entrada (D35)

En CA-68 a CA-73, los cuerpos se envían como bytes JSON con el escape literal `\ud800` y el cliente
se abre con `raise_server_exceptions=False` (§7). «Respuesta JSON estándar» y «no se guarda nada»
tienen el significado de §7. Abajo, `\ud800` dentro de un cuerpo es el escape JSON de 6
caracteres, y el `input` esperado `"\ud800"` es también ese texto de 6 caracteres (en Python,
`r"\ud800"`). «Fichero previo» significa: se hace antes `POST /empleados` con un empleado válido
(y, si se indica, otras operaciones válidas) y se guarda el contenido de `RUTA_DATOS` en bytes.

- **CA-68** (nombre en el alta). Sin datos previos, dos peticiones `POST /empleados`:
  `{"nombre": "\ud800", "email": "ana@empresa.com", "cargo": "analista"}` y
  `{"nombre": "Ana\ud800", "email": "ana@empresa.com", "cargo": "analista"}` → **422** cada una,
  con respuesta JSON estándar y un error con `loc` `["body", "nombre"]` cuyo `input` es `"\ud800"`
  y `"Ana\ud800"` (texto), respectivamente. Después, `GET /empleados` → **200** y `[]`, y
  `RUTA_DATOS` no existe. Control: `POST /empleados` con
  `{"nombre": "Ana 😀", "email": "ana@empresa.com", "cargo": "analista"}` (par de
  sustitutos válido) → **201** con `nombre` = `"Ana 😀"`.
- **CA-69** (email en el alta). Sin datos previos, `POST /empleados` con
  `{"nombre": "Ana", "email": "ana\ud800@empresa.com", "cargo": "analista"}` → **422**, con
  respuesta JSON estándar y un error con `loc` `["body", "email"]` cuyo `input` es
  `"ana\ud800@empresa.com"` (texto). Después, `GET /empleados` → `[]` y `RUTA_DATOS` no existe.
- **CA-70** (cargo en el alta). Sin datos previos, `POST /empleados` con
  `{"nombre": "Ana", "email": "ana@empresa.com", "cargo": "\ud800"}` → **422**, con respuesta JSON
  estándar y un error con `loc` `["body", "cargo"]` cuyo `input` es `"\ud800"` (texto). Después,
  `GET /empleados` → `[]` y `RUTA_DATOS` no existe.
- **CA-71** (PUT). Con un fichero previo (empleado 1 activo), dos peticiones `PUT /empleados/1`:
  `{"nombre": "Ana María", "email": "ana.maria@empresa.com", "cargo": "\ud800"}` (error con `loc`
  `["body", "cargo"]` e `input` `"\ud800"`) y
  `{"nombre": "\ud800", "email": "ana.maria@empresa.com", "cargo": "manager"}` (error con `loc`
  `["body", "nombre"]` e `input` `"\ud800"`) → **422** cada una, con respuesta JSON estándar.
  Después, `GET /empleados/1` → **200** con los datos originales del alta, y el contenido de
  `RUTA_DATOS` es byte a byte el previo.
- **CA-72** (tipo en el alta de un contrato). Con un fichero previo (empleado 1 activo, sin
  contratos), `POST /empleados/1/contratos` con un contrato válido salvo `"tipo": "\ud800"` →
  **422**, con respuesta JSON estándar y un error con `loc` `["body", "tipo"]` cuyo `input` es
  `"\ud800"` (texto). Después, `GET /empleados/1/contratos` → **200** y `[]`, y el contenido de
  `RUTA_DATOS` es byte a byte el previo.
- **CA-73** (otras cadenas de los errores). Con un fichero previo (empleado 1 activo, sin
  contratos), cada una de estas peticiones → **422** con respuesta JSON estándar, y después el
  contenido de `RUTA_DATOS` es byte a byte el previo y `GET /empleados` devuelve solo el empleado 1:
  - `POST /empleados/1/contratos` con un contrato válido salvo `"fecha_inicio": "\ud800"` (error
    con `loc` `["body", "fecha_inicio"]` e `input` `"\ud800"`); después,
    `GET /empleados/1/contratos` → `[]`;
  - `POST /empleados` con `{"\ud800": "x", "nombre": "Ana"}` (faltan `email` y `cargo`): el error
    con `loc` `["body", "email"]` tiene como `input` el objeto `{"\ud800": "x", "nombre": "Ana"}`,
    cuya primera clave es el texto de 6 caracteres `\ud800` (comprueba la sustitución en las
    claves).

## 9. Fuera de alcance

No se implementa ahora, aunque parezca útil:

- Borrar o modificar contratos (`PUT`/`DELETE` de contratos) y consultar un contrato por id.
- Reactivar empleados (`activo` solo cambia de `true` a `false` con `DELETE`).
- Borrado físico de empleados.
- Unicidad del email.
- Comprobar solapamiento de contratos de un mismo empleado.
- Actualización parcial (`PATCH`).
- Incluir los contratos en el detalle del empleado.
- Paginación, ordenación configurable u otros filtros.
- Base de datos, y exclusión mutua entre **varios procesos** (por ejemplo, varios workers de
  uvicorn): el cerrojo de §6.13 protege las peticiones de un único proceso.
- Deshacer el cambio en memoria si `guardar()` falla (duda N-10).
- Autenticación y autorización.
- Cualquier endpoint distinto de los siete de la sección 5.

## 10. Dudas abiertas y suposiciones

### 10.1. Resueltas por el humano («Decisiones del humano» de `docs/enunciado.md`)

Todas están aplicadas en esta spec.

| # | Punto | Decisión aplicada | Dónde |
|---|---|---|---|
| 1 | ¿`fecha_fin` puede faltar? | Opcional, `date \| None`, por defecto `None` («sin fin»). Si viene, `>= fecha_inicio`; si no, 422. | §3.2, CA-30, CA-31 |
| 2 | ¿Qué es «vencido»? | Con `fecha_fin` y `fecha_fin < date.today()`. Termina hoy = vigente; sin `fecha_fin` nunca vence. `vencidos` opcional: sin él todos, `true` vencidos, `false` no vencidos. | §6.8, §6.9, CA-40 a CA-42 |
| 3 | ¿Email único? | No. Unicidad fuera de alcance. | §3.1, CA-09, §9 |
| 4 | ¿Contrato para empleado de baja / inexistente? | Baja: 409 `"El empleado está dado de baja"`. Inexistente: 404. `GET` de contratos funciona con empleados de baja. | §6.6, CA-36, CA-37, CA-45 |
| 5 | ¿`id` entero o UUID? | Entero autoincremental del servidor desde 1, sin reutilizar; tras arrancar, máximo + 1. Igual para `id_contrato`, contador global. | §6.1, CA-02, CA-34, CA-52 |
| 6 | ¿Qué hace el `PUT`? | Sustitución completa de `nombre`, `email`, `cargo` con `EmpleadoCrear`. No cambia `id` ni `activo`. 200 / 404 / 422. | §6.4, CA-20 a CA-24 |
| 7 | ¿`DELETE` y repetición? | 200 con el empleado `activo=false`; idempotente; inexistente 404. | §6.5, CA-25 a CA-27 |
| 8 | Filtros de `GET /empleados` | Opcionales, combinados con Y; sin filtros, todos (también los de baja); `cargo` fuera del enum 422. | §6.3, CA-12 a CA-16 |
| 9 | ¿`id_empleado` en el cuerpo del contrato? | No, solo en la ruta. Entrada sin `id_empleado`; salida con él. | §3.2, CA-35 |
| 10 | ¿Contratos de empleado inexistente? | 404; si existe sin contratos, 200 `[]`. | CA-43, CA-44 |
| 11 | ¿Límites de `salario_anual`? | Mayor que 0; si no, 422. | §3.2, CA-32 |
| 12 | ¿Validaciones de `nombre`? | No vacío y máximo 100 caracteres; si no, 422. | §3.1, CA-05, CA-06 |
| 13 | ¿`id`/`activo` en el alta? | No están en la entrada; se ignoran; `activo=true`. Igual con `id_contrato`. | §6.2, CA-08, CA-35 |
| 14 | Valores exactos de los enums | Minúsculas sin tildes; otro valor 422. | §4, CA-04, CA-10, CA-33 |
| 15 | ¿Contratos solapados? | Se permiten; no se comprueba. Fuera de alcance. | §6.6, §9 |
| 16 | Orden de los listados | Ascendente por `id` / `id_contrato`. | §5, CA-12, CA-40 |
| 17 | JSON inexistente o corrupto al arrancar | Inexistente: datos vacíos, se crea al primer guardado. Corrupto: la app falla al arrancar con error claro y no lo sobrescribe. | §6.12, CA-50, CA-51 |
| 18 | Respuesta de `POST` de contratos | 201 con el contrato, incluidos `id_contrato` e `id_empleado`. | §5, CA-29 |
| 19 | Mensaje exacto del 404 | `"Empleado no encontrado"` en los cinco endpoints con `{id}`. | §5, CA-18, CA-23, CA-27, CA-36, CA-44 |
| 20 | ¿El detalle incluye contratos? | No. | §3.1, CA-17 |
| 21 | Formato de los listados | Lista JSON directa, sin envoltorio ni paginación. | §5 |
| 22 | ¿`PUT` sobre empleado de baja? | Sí; sigue de baja. | §6.4, CA-21 |
| 23 | ¿Qué pasa con los contratos al dar de baja? | Nada; se conservan. | §6.5, CA-28 |
| 24 | Mayúsculas del email | Se acepta la normalización de `EmailStr`; los tests usan minúsculas. | §3.1, §7 |
| 25 | ¿`nombre` con solo espacios? | No: se recorta; si queda vacío, 422. Límite de 100 tras recortar. | §3.1, CA-05, CA-06 |
| 26 | ¿`fecha_inicio` futura? | Sí. | §3.2, CA-39 |
| 27 | ¿Guardado atómico? | **Sustituida por la D30.** (Decía: no; escritura directa; atómica fuera de alcance.) Ya no se aplica. | Ver D30 |
| 28 | Ids no válidos en la ruta | No numérico 422; número inexistente (incluidos 0 y negativos) 404. | §6.11, CA-18, CA-19 |
| 29 | Todo lo no previsto | Comportamiento por defecto de FastAPI y Pydantic v2 (`null`, campos desconocidos ignorados, fechas ISO). | §3, §5 |
| 30 | ¿Escrituras concurrentes? (sustituye a la D27) | Ninguna combinación de peticiones simultáneas puede corromper el JSON ni repetir ids: cada escritura (cambio en memoria y guardado) en exclusión mutua (`storage.cerrojo`), y guardado atómico (temporal en la misma carpeta + `os.replace`). Sin dependencias nuevas. Se quitan de «Fuera de alcance» la escritura atómica y el bloqueo de concurrencia. | §6.12, §6.13, §7, §9, CA-53 a CA-57 |
| 31 | ¿Números no finitos? | `salario_anual` finito: `NaN`, `Infinity`, `-Infinity` y desbordes como `1e999` dan 422. | §3.2, §6.14, CA-58, CA-60 |
| 32 | ¿Errores 500 por la entrada? | Ninguna entrada del cliente provoca 500: `NaN` o infinito en cualquier campo del cuerpo da 422 con el formato habitual de `detail` (manejador de `RequestValidationError` que pasa los no finitos a texto). | §5, §6.14, §7, CA-58, CA-59 |
| 33 | ¿Test de la frontera de «vencido»? | Tests que fijan el día de hoy sin depender de la fecha real: termina hoy = no vencido; terminó ayer = vencido. Punto sustituible: la función `hoy()` de `app/routers/contratos.py`. | §6.8, §6.15, §7, CA-61, CA-62 |
| 34 | ¿Fallo transitorio al sustituir el fichero en Windows? | Si `os.replace` lanza `PermissionError`, `guardar()` reintenta la sustitución hasta 5 veces en total, con pausas breves y crecientes (0,05 × n s, mediante la función sustituible `storage.pausa`). Si sigue fallando, se aplica N-10: se borra el temporal, la excepción se propaga y la API responde 500. Cualquier otro `OSError` se propaga sin reintentar. Sin dependencias nuevas. | §6.13, §7, N-10, CA-63 a CA-67 |
| 35 | ¿Cadenas no representables en UTF-8? | Un sustituto Unicode suelto en cualquier campo de texto del cuerpo (`\ud800` en `nombre`, `email`, `cargo` o `tipo`) da 422 con el formato habitual de `detail`, nunca 500, y no se guarda nada. El manejador del 422 convierte a texto representable cualquier cadena de los errores no codificable en UTF-8, igual que con los `NaN` e infinitos (D32). Sin dependencias nuevas. | §3.1, §5, §6.14, §7, CA-68 a CA-73 |

### 10.2. Dudas nuevas del arquitecto (resueltas por el humano tras revisar la spec)

Todas están resueltas: el humano ha confirmado cada suposición tal como estaba, sin cambios de
contenido. Se numeran `N-xx` para no confundirlas con las decisiones de la sección 10.1.

| ID | Duda | Pregunta al humano | Suposición | Estado y decisión |
|---|---|---|---|---|
| N-01 | La decisión 17 dice «error claro», pero no qué excepción ni qué cuenta como «corrupto». | ¿Qué excepción lanza `cargar()` y qué casos son «corrupto»? | `ValueError` con mensaje que empieza por `"Fichero de datos corrupto"` y la ruta. Es corrupto: JSON inválido (incluido fichero vacío), raíz que no es un objeto con `empleados` y `contratos` como listas, o elementos que no cumplen el modelo de salida. No se intenta reparar nada. (§6.12, CA-51) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-02 | `app/db/` está en `.gitignore` y puede no existir. | ¿`guardar()` debe crear la carpeta? | Sí: `guardar()` crea `app/db/` (`mkdir(parents=True, exist_ok=True)`) antes de escribir. (§6.12) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-03 | Formato físico del fichero JSON. | ¿Importa el formato (sangría, codificación)? | UTF-8, `indent=2`, `ensure_ascii=False`, serializado con `model_dump(mode="json")`. Los tests solo comparan el contenido parseado. (§6.12) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-04 | Prioridad de errores en `POST /empleados/{id}/contratos` cuando el cuerpo es inválido **y** el empleado no existe o está de baja. | ¿Qué error prevalece? | El de FastAPI: 422 primero (se valida antes de ejecutar el endpoint), después 404 y por último 409. (§6.7) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-05 | Dónde viven los almacenes en memoria y cómo se calcula el siguiente id. | ¿Contadores persistidos o calculados? | Listas `storage.empleados` y `storage.contratos`, modificadas en el sitio. El siguiente id se calcula como máximo + 1 en cada alta (equivale a no reutilizar porque no hay borrado físico). No se guardan contadores en el JSON. (§6.1, §7) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-06 | `requirements.txt` no existe todavía y el README explica la instalación con pip. | ¿Se genera al final? | Sí, lo genera el humano en la entrega con `uv export` (paso 6 de `docs/flujo.md`). El README lo indica. | Resuelta. Decisión del humano: se confirma la suposición. |
| N-07 | Dependencias y reglas de Ruff. | ¿Falta alguna? | No se echa en falta ninguna: `fastapi[standard]` incluye `email-validator` (para `EmailStr`) y `httpx` va en el grupo `dev`. Opcionalmente, el plugin `pydantic.mypy` daría un tipado más preciso de los modelos, pero no es necesario y no se añade. | Resuelta. Decisión del humano: se confirma la suposición. |

### 10.3. Dudas nuevas de la ronda D30 a D33 (resueltas por el humano tras revisar la spec)

Todas están resueltas: el humano ha confirmado cada suposición tal como estaba, sin cambios de
contenido (en N-14 añade una comprobación a la decisión).

| ID | Duda | Pregunta al humano | Suposición | Estado y decisión |
|---|---|---|---|---|
| N-08 | D32 pide «el formato habitual de `detail`», pero un `NaN` en `input` no es JSON estándar. | ¿Cómo se representan los valores no finitos dentro de los errores 422? | Como texto: `"NaN"`, `"Infinity"`, `"-Infinity"`, sustituidos de forma recursiva en todo el error; el resto del error, igual que FastAPI. (§6.14, CA-58, CA-59) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-09 | D30 no dice cómo se implementa la exclusión mutua ni si las lecturas la usan. | ¿Qué cerrojo, dónde, y lo usan los `GET`? | `storage.cerrojo = threading.Lock()`; lo adquieren solo las 4 escrituras, incluida la búsqueda del empleado; `guardar()` no lo adquiere; los `GET` no lo usan. Solo protege un proceso; varios procesos quedan fuera de alcance. (§6.13, §9) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-10 | Si `guardar()` falla (por ejemplo, disco lleno), el cambio ya está hecho en memoria. | ¿Se deshace el cambio en memoria? ¿Qué responde la API? | No se deshace; la excepción se propaga y FastAPI responde 500. No es una entrada del cliente, así que no contradice la D32. Deshacerlo queda fuera de alcance. (§9, CA-57) | Resuelta. Decisión del humano: se confirma la suposición. Con la D34, si el fallo es `PermissionError` en `os.replace`, se reintenta antes hasta 5 veces en total, y N-10 se aplica solo si fallan todos los intentos (§6.13, CA-65, CA-66). |
| N-11 | D33 deja al arquitecto el punto que sustituyen los tests. | ¿Qué se sustituye para fijar el día? | La función pública `hoy() -> date` de `app/routers/contratos.py`, a la que el endpoint llama en cada petición. Sin dependencias nuevas (no se usa `freezegun`). (§6.15, §7) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-12 | Nombre y limpieza del fichero temporal del guardado atómico. | ¿Nombre fijo o único? ¿Se borra si falla? | Nombre libre en la misma carpeta, distinto de `RUTA_DATOS`; si algo falla antes de `os.replace`, se borra y se relanza la excepción. (§6.13, CA-56, CA-57) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-13 | Los tests de concurrencia con hilos (CA-53, CA-54) pueden pasar por casualidad aunque no haya cerrojo: no son deterministas. | ¿Basta con ellos? | Se complementan con CA-55, que comprueba de forma determinista que cada `guardar()` se ejecuta con el cerrojo adquirido. Se supone que `TestClient` admite peticiones simultáneas desde varios hilos. | Resuelta. Decisión del humano: se confirma la suposición. Además, se acepta que CA-53 y CA-54 puedan pasar por azar antes de la corrección (T-14), porque CA-55 cubre el cerrojo de forma determinista. |
| N-14 | D31 cita `1e999`; un entero JSON enorme (por ejemplo, `1` seguido de 400 ceros) en `salario_anual` también desborda un `float`. | ¿Necesita un CA propio? | No: lo cubre la regla general de §6.14 (422, nunca 500); no se añade CA. | Resuelta. Decisión del humano: se confirma la suposición. Se ha comprobado que un entero que no cabe en un float ya da 422 (error float_type de Pydantic) con respuesta JSON válida, por lo que no necesita CA propio. |

### 10.4. Dudas nuevas de la ronda D34 (resueltas por el humano tras revisar la spec)

Todas están resueltas: el humano ha confirmado cada suposición tal como estaba, sin cambios de
contenido.

| ID | Duda | Pregunta al humano | Suposición | Estado y decisión |
|---|---|---|---|---|
| N-15 | D34 dice «pausa breve y creciente», sin valores. | ¿Qué pausas exactas? | Lineales: `0.05 * n` s tras el intento fallido `n` (0,05; 0,10; 0,15; 0,20), 0,5 s como máximo en total; sin pausa tras el último intento. Fijas, para que los CA sean deterministas. (§6.13, CA-63 a CA-65) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-16 | D34 deja abierto cómo evitar que los tests esperen. | ¿Qué punto se sustituye? | La función pública `storage.pausa(segundos)`, llamada por su nombre en cada reintento; no `time.sleep`, que es global para todo el proceso. (§7) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-17 | ¿Se reintenta con el mismo temporal o se reescribe uno nuevo? | ¿Reutilizar el temporal? | El mismo temporal en todos los intentos (ya está escrito y cerrado); se borra solo si se renuncia. (§6.13, CA-63) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-18 | Las pausas se hacen con el cerrojo adquirido. | ¿Es aceptable que las demás escrituras esperen hasta 0,5 s? | Sí: soltar el cerrojo durante la pausa permitiría que otra escritura guardase entre medias y complicaría el diseño. Las lecturas no esperan. (§6.13) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-19 | D34 nace en Windows, pero `PermissionError` existe en cualquier sistema. | ¿El reintento depende del sistema operativo? | No: se reintenta ante `PermissionError` en cualquier sistema (es lo más simple y los tests no dependen de la plataforma). (§6.13) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-20 | Excepción relanzada tras 5 fallos y cuerpo del 500. | ¿Qué excepción se propaga y qué cuerpo tiene el 500? | Se relanza la `PermissionError` del último intento. El cuerpo del 500 es el por defecto de FastAPI/Starlette; los tests solo comprueban el código. (§6.13, §7, CA-65, CA-66) | Resuelta. Decisión del humano: se confirma la suposición. |

### 10.5. Dudas nuevas de la ronda D35 (resueltas por el humano tras revisar la spec)

Todas están resueltas: N-21, N-23 y N-25 se confirman tal como estaban; N-22 se corrige y N-24 se
confirma con lo comprobado por el humano.

| ID | Duda | Pregunta al humano | Suposición | Estado y decisión |
|---|---|---|---|---|
| N-21 | D35 pide convertir a «texto representable» las cadenas no codificables, pero no dice cómo. | ¿Qué texto sustituye a un sustituto suelto en los errores? | `valor.encode("utf-8", "backslashreplace").decode("utf-8")`: cada sustituto pasa a ser el texto `\ud800` (6 caracteres) y el resto de la cadena se conserva. Es determinista, no pierde información y no necesita dependencias. Se descartan `"?"` y `U+FFFD`, que ocultan qué carácter llegó. (§6.14, CA-68 a CA-73) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-22 | En `nombre` (y quizá en `email`) un sustituto suelto puede pasar la validación de Pydantic: se guardaría en memoria y el fallo llegaría después, al responder o al guardar (500 con el cambio ya hecho, N-10). | ¿Dónde se rechaza? | En la validación del modelo `EmpleadoCrear`, con `loc` `["body", "nombre"]` o `["body", "email"]`, antes de ejecutar el endpoint; si Pydantic o `EmailStr` ya lo rechazan, no se añade nada. No se fijan el `type` ni el `msg` del error (dependen de quién lo rechace); sí el código y el `loc`. (§3.1, §6.14, CA-68, CA-69, CA-71) | Resuelta. Decisión del humano: se corrige. Pydantic ya rechaza un sustituto suelto en `nombre` (error `string_unicode`, también en `"Ana\ud800"`), `EmailStr` lo rechaza en `email` (`value_error`) y el par válido `"Ana 😀"` se acepta. No se añade validación en el modelo: el 500 se produce solo en el manejador del 422, al serializar el `input`. T-18 toca solo `app/main.py`. La regla de §3.1 y §6.14 se mantiene como comportamiento, que ya cumplen Pydantic y `EmailStr`. |
| N-23 | D35 habla de «cualquier cadena de los errores». Un sustituto también puede venir en una **clave** del objeto JSON, que aparece en el `input` de un error de campo que falta. | ¿Se convierten también las claves? | Sí: la sustitución recorre valores y claves de diccionarios, listas y tuplas. Una clave desconocida con sustituto en un cuerpo por lo demás válido se ignora (§3) y no provoca error. (§6.14, CA-73) | Resuelta. Decisión del humano: se confirma la suposición. |
| N-24 | D35 se refiere al cuerpo. Los parámetros de query (`cargo`, `activo`, `vencidos`), la ruta y los cuerpos con bytes que no son UTF-8 válido (no escapes) no se mencionan. | ¿Hay que cubrirlos? | No en esta ronda: no se añaden CA. Se mantiene la regla general de §6.14 («ninguna entrada del cliente provoca 500»); si el QA encuentra un 500 por esa vía, se tratará como hallazgo con destino `arquitecto`. | Resuelta. Decisión del humano: se confirma la suposición. Comprobado con el código actual: un cuerpo con bytes que no son UTF-8 da 400, y un sustituto o un byte inválido en la query (`cargo`, `vencidos`) o en la ruta (`/empleados/{id}`) da 422. Ninguno da 500. |
| N-25 | Un par de sustitutos válido (`😀`) no debe rechazarse por error. | ¿Se acepta? | Sí: el JSON lo convierte en un carácter normal (😀) y se acepta en `nombre`. Se comprueba como control dentro de CA-68 (sin CA propio, para que el CA falle antes de la corrección). | Resuelta. Decisión del humano: se confirma la suposición. |

## 11. Trazabilidad con la rúbrica

| Criterio de la rúbrica | Criterios de aceptación |
|---|---|
| 1. Modelo Empleado (campos `id`, `nombre`, `email`, `cargo` enum, `activo`; rechaza email inválido y cargo fuera del enum) | CA-01, CA-03 ★, CA-04, CA-05, CA-06, CA-07, CA-08, CA-09, CA-10, CA-24, CA-59, CA-68, CA-69, CA-70, CA-71, CA-73 |
| 2. Modelo Contrato y relación con Empleado | CA-29 ★, CA-30, CA-31, CA-32, CA-33, CA-34, CA-35, CA-36, CA-37, CA-38, CA-39, CA-40, CA-58, CA-59, CA-72, CA-73 |
| 3. Endpoints CRUD de empleados (POST 201, GET lista, GET id con 404, PUT, DELETE) | CA-01 ★, CA-02, CA-11, CA-12, CA-13 ★, CA-14, CA-15, CA-16, CA-17, CA-18, CA-19, CA-20, CA-21, CA-22, CA-23, CA-24, CA-25, CA-26, CA-27, CA-28, CA-53, CA-68, CA-71 |
| 4. Endpoints de contratos (`POST` y `GET` con `vencidos=true`, contra un empleado real) | CA-29 ★, CA-36, CA-37, CA-40, CA-41, CA-42, CA-43, CA-44, CA-45, CA-46, CA-54, CA-61, CA-62, CA-72 |
| 5. Pruebas con pytest (alta correcta, validación rechazada, listado con filtros, registro de contrato) | **CA-01** (alta correcta), **CA-03** (validación rechazada), **CA-13** (listado con filtros), **CA-29** (registro de contrato) |
| Requisito del enunciado sin criterio propio: persistencia en `empleados.json` (con D30, D31, D34 y D35) | CA-47, CA-48, CA-49, CA-50, CA-51, CA-52, CA-53, CA-54, CA-55, CA-56, CA-57, CA-60, CA-63, CA-64, CA-65, CA-66, CA-67, CA-68 a CA-73 (no se guarda nada) |

★ = una de las 4 pruebas obligatorias del criterio 5.
