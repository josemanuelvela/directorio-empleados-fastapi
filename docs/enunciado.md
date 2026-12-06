# Actividad 1 (módulo 2). Directorio de empleados y contratos con FastAPI

## Contexto

Vas a desarrollar una API REST en Python 3.13 o 3.14 con FastAPI que administre un directorio de empleados de una empresa y los contratos laborales asociados a cada uno. Es un caso práctico distinto al proyecto integrador del programa (gestor de tareas) y está pensado para que ejercites de forma aislada el diseño de una API REST estructurada en varios archivos, los modelos Pydantic y las pruebas con pytest.

## Objetivos

- Diseñar una API REST con FastAPI organizada en múltiples archivos (*routers*, modelos, almacenamiento).
- Modelar empleados y contratos laborales con Pydantic, incluyendo validaciones y enumeraciones.
- Persistir los datos en un fichero `empleados.json` (lectura y escritura) o en memoria.
- Implementar *endpoints* CRUD para empleados y *endpoints* específicos para gestionar sus contratos.
- Cubrir el código con pruebas unitarias usando pytest y TestClient de FastAPI.

## Enunciado

Crea un proyecto Python 3.13 o 3.14 que exponga una API REST con FastAPI y persistencia en JSON. La estructura recomendada es:

- `main.py`: arranque de FastAPI y registro de *routers*.
- `models.py`: modelos Pydantic `Empleado`, `Contrato` y enums de cargo y tipo de contrato.
- `routers/empleados.py`: *endpoints* de empleados.
- `routers/contratos.py`: *endpoints* de contratos asociados a cada empleado.
- `storage.py`: funciones de carga y guardado contra `empleados.json`.
- `tests/test_empleados.py` y `tests/test_contratos.py`: pruebas con pytest y TestClient.

## Pautas de elaboración

Modela empleado con al menos los campos `id` (entero o UUID), `nombre`, `email`, `cargo` (enum: desarrollador, analista, *manager*, soporte) y `activo` (bool). Modela contrato con `id_contrato`, `id_empleado`, `fecha_inicio`, `fecha_fin`, `salario_anual` (float) y `tipo` (enum: indefinido, temporal, prácticas).

Implementa los siguientes *endpoints* REST:

- `POST /empleados`: alta de empleado. Devuelve 201.
- `GET /empleados`: listado. Permite filtrar por cargo o por activo con query params.
- `GET /empleados/{id}`: detalle. Devuelve 404 si no existe.
- `PUT /empleados/{id}`: actualización.
- `DELETE /empleados/{id}`: baja lógica (poner `activo=False`).
- `POST /empleados/{id}/contratos`: registrar un contrato para un empleado.
- `GET /empleados/{id}/contratos`: listar contratos del empleado, con filtro `vencidos=true`.

Configura el almacenamiento para que cada operación de escritura persista en `empleados.json` (carga al iniciar, guarda tras cada cambio).

Escribe al menos cuatro pruebas con pytest que cubran: alta correcta de empleado, validación rechazada (email inválido o cargo no permitido), listado con filtros, y registro de contrato asociado a un empleado existente.

## Criterios de evaluación

| Criterio | Descripción | Puntuación máxima (puntos) | Peso |
|---|---|---|---|
| Criterio 1. Modelo Empleado con FastAPI/Pydantic | El modelo Empleado existe con los campos id, nombre, email, cargo (enum) y activo, y rechaza email inválido y cargo fuera del enum. | 2 | 20 % |
| Criterio 2. Modelo Contrato y relación con Empleado | El modelo Contrato existe con id_contrato, id_empleado, fecha_inicio, fecha_fin, salario_anual y tipo (enum), y se asocia a un empleado existente. | 2 | 20 % |
| Criterio 3. Endpoints CRUD de empleados | Existen y funcionan los cinco *endpoints*: POST, GET lista, GET por id, PUT, DELETE. POST devuelve 201, GET por id inexistente devuelve 404. | 2 | 20 % |
| Criterio 4. Endpoints de contratos | Existen `POST /empleados/{id}/contratos` y `GET /empleados/{id}/contratos` con filtro `vencidos=true`. Ambos funcionan contra un empleado real. | 2 | 20 % |
| Criterio 5. Pruebas con pytest | Existen al menos cuatro pruebas con pytest y TestClient: alta correcta, validación rechazada, listado con filtros y registro de contrato. Todas pasan al ejecutar pytest. | 2 | 20 % |
| **Total** | | **10** | **100 %** |

---

## Decisiones del humano sobre lo que el enunciado no concreta

Estas decisiones las ha tomado el humano antes de empezar y tienen la misma autoridad que el
enunciado. El arquitecto las aplica en la spec y las registra en «Dudas abiertas y suposiciones»
como **resueltas**, con la decisión tomada.

| # | Punto | Decisión |
|---|---|---|
| 1 | ¿`fecha_fin` puede faltar? | **Sí, es opcional**: `date \| None`, por defecto `None`, que significa «sin fecha de fin» (por ejemplo, un contrato indefinido). Si viene informada, debe ser igual o posterior a `fecha_inicio`; si no, la petición se rechaza con **422**. |
| 2 | ¿Qué es un contrato vencido? | Un contrato **con** `fecha_fin` y `fecha_fin < date.today()`. Un contrato que termina hoy sigue vigente hoy, y uno sin `fecha_fin` nunca vence. El filtro `vencidos` es opcional (`bool \| None`): sin parámetro, todos los contratos; `vencidos=true`, solo los vencidos; `vencidos=false`, solo los no vencidos. |
| 3 | ¿El email debe ser único? | **No.** Pueden existir varios empleados con el mismo email. La unicidad va a «Fuera de alcance». |
| 4 | ¿Contrato para un empleado dado de baja? | `POST /empleados/{id}/contratos` para un empleado con `activo=false` devuelve **409** con el detalle `"El empleado está dado de baja"`. Si el empleado no existe, **404**. `GET /empleados/{id}/contratos` funciona también con empleados dados de baja. |
| 5 | ¿`id` entero o UUID? | **Entero autoincremental** asignado por el servidor, empezando en 1 y sin reutilizar ids. Al arrancar, el siguiente id es el máximo de los guardados + 1 (o 1 si no hay datos). Lo mismo para `id_contrato`, con un contador global, no por empleado. |
| 6 | ¿Qué hace el `PUT`? | **Sustitución completa** de `nombre`, `email` y `cargo`, con el mismo modelo de entrada que el alta (los tres obligatorios). **No cambia `id` ni `activo`**: `activo` solo cambia con el `DELETE`. Devuelve **200** con el empleado actualizado. Empleado inexistente: **404**. Datos inválidos: **422**. |
| 7 | ¿Qué devuelve el `DELETE`? ¿Y si se repite? | **200** con el empleado, ya con `activo=false`. Repetirlo sobre un empleado ya dado de baja no da error: devuelve **200** igual (idempotente). Empleado inexistente: **404**. |
| 8 | Filtros de `GET /empleados` | `cargo` y `activo` son opcionales y, si vienen los dos, **se combinan con Y**. Sin filtros se listan **todos** los empleados, incluidos los dados de baja. Un `cargo` que no está en el enum da **422**. |
| 9 | ¿`id_empleado` va en el cuerpo del `POST` de contratos? | **No: solo en la ruta.** El modelo de entrada del contrato no lleva `id_empleado`; el de salida sí. |
| 10 | ¿Contratos de un empleado inexistente? | `GET /empleados/{id}/contratos` de un empleado inexistente devuelve **404**. Si el empleado existe y no tiene contratos, **200** con una lista vacía. |
| 11 | ¿`salario_anual` tiene límites? | Debe ser **mayor que 0**; si no, **422**. |
| 12 | ¿Validaciones de `nombre`? | Texto **no vacío** y de **100 caracteres como máximo**; si no, **422**. |
| 13 | ¿El cliente puede enviar `id` o `activo` en el alta? | **No.** No están en el modelo de entrada: si vienen, se ignoran, y todo empleado nuevo empieza con `activo=true`. Lo mismo con `id_contrato` en el alta de contratos. |
| 14 | ¿Valores exactos de los enums? | En minúsculas y sin tildes. `cargo`: `desarrollador`, `analista`, `manager`, `soporte`. `tipo`: `indefinido`, `temporal`, `practicas`. Cualquier otro valor da **422**. |
| 15 | ¿Puede un empleado tener contratos solapados en el tiempo? | **Sí, no se comprueba.** Va a «Fuera de alcance». |
| 16 | ¿En qué orden salen los listados? | Por identificador ascendente: los empleados por `id` y los contratos por `id_contrato`. |
| 17 | ¿Qué pasa si `empleados.json` no existe o está corrupto al arrancar? | Si **no existe**, se empieza con los datos vacíos (el fichero se crea al primer guardado). Si **existe pero está corrupto**, la app falla al arrancar con un error claro y **no lo sobrescribe**, para no perder datos. |
| 18 | ¿Qué devuelve `POST /empleados/{id}/contratos`? | **201** con el contrato creado, incluidos `id_contrato` e `id_empleado`. |
| 19 | ¿Mensaje exacto del 404? | `"Empleado no encontrado"`, el mismo en `GET`, `PUT` y `DELETE` de `/empleados/{id}` y en los dos endpoints de contratos. |
| 20 | ¿El detalle de un empleado incluye sus contratos? | **No.** `GET /empleados/{id}` devuelve solo el empleado; los contratos se consultan con `GET /empleados/{id}/contratos`. |
| 21 | ¿Formato de los listados? | Una **lista JSON directa** (`[...]`), sin envoltorio ni paginación. |
| 22 | ¿Se puede hacer `PUT` sobre un empleado dado de baja? | **Sí**: se actualizan sus datos y sigue dado de baja. |
| 23 | Al dar de baja a un empleado, ¿qué pasa con sus contratos? | **Nada**: se conservan tal cual, sin cerrarlos ni modificarlos. |
| 24 | ¿Se respetan las mayúsculas del email? | Se acepta la **normalización de `EmailStr`**, que pasa el dominio a minúsculas (`Ana@EMPRESA.com` se guarda como `Ana@empresa.com`). Los tests usan emails en minúsculas. |
| 25 | ¿Un `nombre` con solo espacios es válido? | **No.** Se recortan los espacios de los extremos; si queda vacío, **422**. El límite de 100 caracteres se aplica después de recortar. |
| 26 | ¿`fecha_inicio` puede ser futura? | **Sí**: se pueden registrar contratos que empiezan más adelante. |
| 27 | ¿El guardado del JSON debe ser atómico? | **No**: escritura directa del fichero. La escritura atómica va a «Fuera de alcance». Sustituida por D30. |
| 28 | ¿Ids no válidos en la ruta? | Un id que no es un número (`/empleados/abc`) da **422**, automático de FastAPI. Un número que no existe, incluidos 0 y negativos, da **404**. |
| 29 | Todo lo no previsto aquí | Se aplica el **comportamiento por defecto de FastAPI y Pydantic v2**. Por ejemplo: `fecha_fin` sin valor se devuelve como `null`, los campos desconocidos del cuerpo se ignoran y las fechas van en formato ISO (`AAAA-MM-DD`). |
| 30 | ¿Escrituras concurrentes? | Ninguna combinación de peticiones simultáneas puede corromper `empleados.json` ni repetir ids. Cada operación de escritura (el cambio en memoria y el guardado) se hace en **exclusión mutua**, y el guardado es **atómico**: se escribe en un fichero temporal de la misma carpeta y se sustituye con `os.replace`. Sin dependencias nuevas. |
| 31 | ¿Números no finitos? | `salario_anual` debe ser un **número finito**: `NaN`, `Infinity`, `-Infinity` y los valores que desbordan, como `1e999`, dan **422**. |
| 32 | ¿Errores 500 por la entrada? | Ninguna entrada del cliente puede provocar un **500**: un `NaN` o un infinito en cualquier campo del cuerpo da **422**, con el formato habitual de `detail`. |
| 33 | ¿Test de la frontera de «vencido»? | Tiene que haber tests que **fijen el día de hoy**, sin depender de la fecha real, y comprueben que un contrato que termina hoy **no** está vencido y uno que terminó ayer **sí**. El arquitecto define el punto que sustituyen los tests. |
| 34 | ¿Fallo transitorio al sustituir el fichero en Windows? | Si `os.replace` lanza `PermissionError` (otro proceso, como el antivirus o el indexador, tiene el fichero abierto un instante), `guardar()` reintenta la sustitución hasta 5 veces en total, con una pausa breve y creciente entre intentos. Si sigue fallando, se aplica N-10: se borra el temporal, la excepción se propaga y la API responde 500. Cualquier otro `OSError` se propaga sin reintentar. Sin dependencias nuevas. |
| 35 | ¿Cadenas no representables en UTF-8? | Un sustituto Unicode suelto en cualquier campo de texto del cuerpo (por ejemplo, el escape JSON `\ud800` en `nombre`, `email`, `cargo` o `tipo`) da **422** con el formato habitual de `detail`, nunca 500, y no se guarda nada. El manejador del 422 convierte a texto representable cualquier cadena de los errores que no se pueda codificar en UTF-8, igual que ya hace con los `NaN` e infinitos (D32). Sin dependencias nuevas. |
