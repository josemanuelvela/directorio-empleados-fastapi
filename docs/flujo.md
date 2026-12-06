# Flujo de trabajo con agentes

Este documento explica cómo se ha construido el proyecto con un equipo de subagentes de IA: qué
agentes hay, por qué se ha organizado así, qué hace el humano en cada fase y qué resultado dio cada
una. Lo mantiene el humano; ningún agente lo modifica.

## 1. El sistema de agentes

| Fichero | Qué es |
|---|---|
| `docs/enunciado.md` | Entrada del arquitecto: el enunciado y la rúbrica, más las «Decisiones del humano» (29 previas a la entrega y D30 a D35 tras las revisiones) sobre lo que el enunciado no concreta (resumen en la sección 3) |
| `AGENTS.md` | Reglas del proyecto para cualquier agente: stack, entorno, carpetas, comandos, reglas en tres niveles (siempre / preguntar antes / nunca) y orquestación |
| `CLAUDE.md` | Importa `AGENTS.md` (`@AGENTS.md`) para Claude Code, más dos notas propias del arnés |
| `.claude/agents/arquitecto.md` | Convierte el enunciado en spec, tareas, `pyproject.toml`, `README.md` y esqueleto |
| `.claude/agents/tester.md` | Escribe los tests antes que el código y comprueba que fallan (fase roja) |
| `.claude/agents/desarrollador.md` | Implementa hasta que pasan todos los tests (fase verde), con mypy y Ruff limpios |
| `.claude/agents/qa-tester.md` | Revisor de solo lectura: audita código y tests contra la spec, la rúbrica y `AGENTS.md` |
| `.claude/settings.json` | Configuración de Claude Code: permisos que imponen parte de las reglas (qué comandos se permiten y cuáles se bloquean) y commits sin atribución de Claude |

```text
                          ┌─ cadena: un solo prompt ─┐
enunciado → arquitecto ─▶ humano → tester → desarrollador → qa-tester ─▶ humano → entrega
               ▲          revisa      ▲           ▲             │        revisa
               └── spec ──────────────┴── tests ──┴── código ───┘  (máximo 3 vueltas)
```

## 2. Decisiones y su motivo

| Decisión | Motivo |
|---|---|
| Patrón **secuencial** (SDD: spec → tests → código → revisión) | Cada fase necesita la salida de la anterior, así que no se puede paralelizar; tampoco hay tipos de petición distintos que justifiquen un enrutamiento |
| El arquitecto se lanza **solo** y el humano revisa la spec antes de seguir | Es el punto de control más importante (guía del módulo 2, sección 4): corregir la spec cuesta minutos; corregir tests y código, mucho más |
| **Tester → desarrollador → QA encadenados** en un solo prompt, parando si una fase no termina bien | La guía (sección 3) permite que la sesión principal encadene fases. Ahorra prompts sin perder control: cada fase tiene una condición de «termina bien», las dudas paran la cadena, y un commit por fase conserva la prueba de la fase roja. Los subagentes siguen sin lanzarse entre ellos |
| **Bucle automático** ante un KO del QA, solo para hallazgos de tests o de código | Es el bucle de agentes de la clase 5: el QA devuelve el trabajo a quien lo hizo sin intervención humana. Los hallazgos de spec paran el bucle porque la spec es la fuente de verdad y solo cambia con revisión humana |
| La **spec es la fuente de verdad** y lleva una tabla de trazabilidad con la rúbrica | Cada criterio de aceptación es un test; la tabla garantiza que ningún criterio de evaluación queda sin cubrir |
| **29 decisiones funcionales tomadas antes de lanzar al arquitecto**, en `docs/enunciado.md` (resumen en la sección 3) | Un estudio funcional del enunciado encontró 29 puntos sin concretar. Decidirlos antes fija lo que comprueban la rúbrica y los tests (códigos, mensajes, filtros, validaciones) y ahorra vueltas al bucle de dudas. El arquitecto las aplica y las registra como resueltas |
| Las dudas nuevas se cierran **a través del arquitecto** | Cada decisión del humano queda escrita en la spec y no solo en la conversación |
| Si cambia la spec de algo ya implementado, el arquitecto **crea tareas nuevas** | No se reescribe la historia de lo que ya está hecho |
| **Cuatro agentes** con zonas de escritura separadas | Cada uno recibe solo lo que necesita; el tester no ve la implementación y el revisor no puede editar |
| Revisor (**qa-tester**) de solo lectura y con contexto limpio | Quien ha hecho el trabajo tiende a darlo por bueno; un revisor que no ha visto el proceso es más exigente |
| **Máximo 3 vueltas** de QA | Un bucle de agentes sin límite consume muchos tokens y no garantiza terminar; con el bucle automático, el límite es imprescindible (clase 5) |
| Modelos: `opus` para el arquitecto, `sonnet` para los demás | Planificar exige más razonamiento; ejecutar y auditar, menos |
| **Ningún agente instala paquetes**: lo hace el humano | Evita que entre una dependencia no revisada; `settings.json` lo bloquea, no solo el texto |
| Permisos reales en `.claude/settings.json` | Una regla en `AGENTS.md` es una instrucción que el modelo puede saltarse; un `deny` lo impide |
| Commits **sin atribución de Claude** (`attribution` vacío en `.claude/settings.json`) | La autoría del código y de las decisiones es del alumno; el uso de agentes ya queda explicado en este documento y en el arnés |
| **uv** y `pyproject.toml`; `requirements.txt` generado al final | uv crea entornos reproducibles con `uv.lock`; el enunciado pide `requirements.txt` en la entrega |
| Python **3.13** | El enunciado admite 3.13 o 3.14; 3.13 es la rama estable de seguridad |
| **Ruff** configurado en `pyproject.toml` | El linter es determinista y el agente probabilístico: el estilo lo comprueba Ruff, no el modelo |
| mypy con `disallow_untyped_defs = true` | La regla «anotaciones de tipo completas» de `AGENTS.md` la comprueba mypy, que es determinista, y no solo el QA leyendo el código |
| Código de entrega: tipos completos, `response_model` y docstrings | La rúbrica no puntúa el estilo, pero se entrega código limpio sin depender de un refactor posterior |
| Persistencia en un único `empleados.json` con ruta calculada con `Path(__file__)` | Cumple el enunciado; los tests cambian la ruta por un fichero temporal y nunca tocan los datos reales |
| Sin skills ni MCP | La actividad no los necesita: no hay base de datos ni servicios externos, y ningún procedimiento se repite entre proyectos |
| `AGENTS.md` por debajo de 150 líneas | Se carga en todas las sesiones; lo que solo necesita un agente va en su fichero (por ejemplo, el `pyproject.toml` en `arquitecto.md`) |

## 3. Decisiones funcionales previas

Resumen de las 29 decisiones del humano. El texto completo, que es el que lee el arquitecto, está en
la sección «Decisiones del humano» de `docs/enunciado.md`: si una cambia, se cambia allí y aquí.

| # | Decisión |
|---|---|
| 1 | `fecha_fin` es opcional (`None` = sin fecha de fin); si viene, debe ser igual o posterior a `fecha_inicio` (si no, 422) |
| 2 | Vencido = con `fecha_fin` y `fecha_fin < date.today()`. Filtro `vencidos` opcional: sin parámetro, todos; `true`, vencidos; `false`, no vencidos |
| 3 | El email no es único (fuera de alcance) |
| 4 | Contrato para un empleado dado de baja: 409 con `"El empleado está dado de baja"` |
| 5 | `id` e `id_contrato` enteros autoincrementales desde 1, sin reutilizar; al arrancar, el máximo guardado + 1 |
| 6 | `PUT`: sustitución completa de `nombre`, `email` y `cargo`; no cambia `id` ni `activo` |
| 7 | `DELETE`: 200 con el empleado; repetirlo también da 200; inexistente, 404 |
| 8 | Filtros `cargo` y `activo` combinados con Y; sin filtros, todos, incluidos los de baja |
| 9 | `id_empleado` solo en la ruta del alta de contratos, no en el cuerpo |
| 10 | Contratos de un empleado inexistente: 404; si no tiene contratos, lista vacía |
| 11 | `salario_anual` mayor que 0 |
| 12 | `nombre` no vacío y de 100 caracteres como máximo |
| 13 | `id`, `activo` e `id_contrato` se ignoran en las altas; todo empleado nuevo empieza con `activo=true` |
| 14 | Enums en minúsculas y sin tildes (`manager`, `practicas`…); otro valor, 422 |
| 15 | Contratos solapados permitidos (fuera de alcance) |
| 16 | Listados ordenados por identificador ascendente |
| 17 | JSON inexistente: datos vacíos; corrupto: error al arrancar, sin sobrescribirlo |
| 18 | `POST` de contratos: 201 con el contrato creado |
| 19 | Mensaje del 404: `"Empleado no encontrado"`, el mismo en todos los endpoints |
| 20 | El detalle del empleado no incluye sus contratos |
| 21 | Listados como lista JSON directa, sin paginación |
| 22 | `PUT` sobre un empleado dado de baja: permitido; sigue de baja |
| 23 | Dar de baja a un empleado no modifica sus contratos |
| 24 | Email: se acepta la normalización de `EmailStr` (dominio en minúsculas) |
| 25 | `nombre`: se recortan los espacios de los extremos; si queda vacío, 422 |
| 26 | `fecha_inicio` futura: permitida |
| 27 | Guardado del JSON directo, no atómico (fuera de alcance) |
| 28 | Id no numérico en la ruta: 422; número inexistente (incluidos 0 y negativos): 404 |
| 29 | Todo lo no previsto: comportamiento por defecto de FastAPI y Pydantic v2 |

Las decisiones D30 a D35 se tomaron después de la entrega: D30 a D33 tras la primera revisión independiente, D34 tras la verificación final y D35 tras la segunda revisión independiente (ver sección 6).

## 4. Paso a paso

Cada fase termina con un commit, para que el historial muestre qué produjo cada agente. Los hace el
humano, salvo en la cadena del paso 4, donde los hace la sesión principal al cerrar cada fase.
Los prompts son cortos porque el contexto está en los ficheros; todos terminan en «y para».

### 0. Preparación (humano)

1. `git init`, `.gitignore` y los ficheros del sistema de agentes (`AGENTS.md`, `CLAUDE.md`,
   `.claude/`) y de `docs/` (`enunciado.md` y este fichero). Commit: «Inicio».
2. Estudio funcional del enunciado: decidir los puntos que no concreta y añadirlos a la sección
   «Decisiones del humano» de `docs/enunciado.md` (sección 3 de este fichero). No tiene commit
   propio: las 29 decisiones entraron en el primer commit al reiniciar el repositorio.
3. Abrir Claude Code en la carpeta del proyecto: `claude`.

### 1. Arquitecto: primera versión de la spec

> Lanza el subagente arquitecto para analizar `docs/enunciado.md`. Cuando termine, muéstrame su
> informe completo y para.

Revisar la spec, las tareas, la tabla de trazabilidad con la rúbrica, `pyproject.toml` y
`README.md`. En «Dudas abiertas», comprobar que las 29 decisiones previas aparecen como resueltas
y aplicadas, y decidir solo las dudas **nuevas**. Commit: «Arquitecto v1».

### 2. Arquitecto: aplicar las decisiones (solo si hay dudas nuevas; se repite hasta que no queden)

> He revisado la spec. Decisiones: D-01: … D-02: … Lanza el subagente arquitecto para que
> actualice la spec y las tareas y marque estas dudas como resueltas, con la decisión tomada.
> Cuando termine, muéstrame qué ha cambiado y para.

Se sale del bucle cuando «Dudas abiertas» no tiene ninguna sin resolver. Commit: «Arquitecto vN».

### 3. Entorno (humano, en su propia terminal)

```powershell
uv python install 3.13      # instalar Python 3.13 si no está (una vez)
uv python pin 3.13          # fijar la versión del proyecto (crea .python-version)
uv sync                     # crear el .venv e instalar las dependencias (crea uv.lock)
```

`settings.json` impide que los agentes ejecuten estos comandos. Commit: «Humano: entorno».

### 4. Cadena tester → desarrollador → qa-tester, con bucle automático (un solo prompt)

> He revisado la spec y he creado el entorno. Ejecuta la cadena tester → desarrollador → qa-tester
> siguiendo «Subagentes y orquestación» de `AGENTS.md`, incluido el bucle automático de correcciones
> del QA (máximo 3 vueltas), con un commit al cerrar cada fase. Para en los casos que indica
> `AGENTS.md` y muéstrame el informe. Al final, muéstrame el resultado de cada fase y de cada vuelta,
> y el último informe completo del QA, y para.

La sesión principal hace los commits de cada fase: «Tester: fase roja», «Desarrollador: verde»,
«QA vuelta 1» y, si hay KO de tests o de código, los de cada corrección y vuelta («Tester: corrección
vuelta N», «Desarrollador: corrección vuelta N», «QA vuelta N»). Claude Code pedirá permiso para
cada commit. Al terminar, revisar:

- que el commit «Tester: fase roja» existe y que en él todos los tests fallaban por una aserción;
- cuántas vueltas de QA hubo y qué corrigió cada una;
- el último veredicto del QA:
  - **OK** u **OK con warnings revisados:** pasar al paso 6;
  - si la cadena paró antes, o tras la vuelta 3 sigue en KO: paso 5.

### 5. Decisiones del humano (solo si la cadena paró)

La cadena para y te devuelve el control en estos casos:

- **Dudas del tester:** volver al paso 2 con el arquitecto y después relanzar la cadena desde el
  tester.
- **Hallazgos del QA con destino `arquitecto` o `humano`:** la spec solo cambia con revisión humana.
  Decidir, lanzar al arquitecto si hace falta y después relanzar la cadena desde la fase afectada.
- **Una fase que no termina bien** (por ejemplo, el desarrollador no llega al 100 % en verde o ve un
  conflicto con un test): decidir quién corrige.
- **KO tras la vuelta 3:** el bucle no sigue; decidir cómo continuar.

### 6. Verificación final y entrega (humano)

1. Comprobar por cuenta propia, sin fiarse de los informes:

   ```powershell
   uv run --no-sync python -m pytest -q
   uv run --no-sync python -m mypy app
   uv run --no-sync ruff check .
   uv run --no-sync ruff format --check .
   git status                  # los tests no deben haber creado app/db/empleados.json
   uv run --no-sync fastapi dev
   ```

   Y probar la API en http://127.0.0.1:8000/docs: alta, listado con filtros, detalle, 404,
   baja lógica y contratos con `vencidos=true`.
2. Rellenar el **registro de ejecución** (sección 5).
3. Generar `requirements.txt`. Incluye las dependencias de desarrollo, para poder ejecutar los tests
   con pip:

   ```powershell
   uv export --format requirements-txt --no-hashes --no-emit-project -o requirements.txt
   ```

4. Si el código está en un repositorio público, poner el enlace en `README.md`.
5. Commit: «Entrega».
6. Generar el zip. `git archive` solo incluye lo versionado: deja fuera `.venv`, `__pycache__` y
   las cachés, como pide el enunciado.

   ```powershell
   git archive --format=zip -o actmod2_nombre_apellido.zip HEAD
   ```

7. Subir el zip en la tarea de la Actividad 1 del aula y, en el texto de la entrega, resumir el
   sistema de agentes y remitir a este fichero.

## 5. Registro de ejecución

El zip no incluye el historial de git; esta tabla deja constancia de lo que dio cada fase, incluida
la fase roja.

| Paso | Fecha | Resultado | Commit |
|---|---|---|---|
| 0. Preparación y decisiones previas | 04/12/2026 | Arnés de agentes, configuración y 29 decisiones funcionales en `docs/enunciado.md` | Primer commit del repositorio |
| 1. Arquitecto v1 | 04/12/2026 | 52 criterios de aceptación, 10 tareas; 29 decisiones previas aplicadas; 7 dudas nuevas (D-01 a D-07) con suposición; pyproject.toml con [tool.mypy] | Arquitecto v1 |
| 2. Arquitecto v2 | 04/12/2026 | Dudas nuevas confirmadas por el humano y marcadas como resueltas; renumeradas de D-01…D-07 a N-01…N-07 para no confundirlas con las 29 decisiones; sin dudas abiertas. Solo cambia docs/spec.md | Arquitecto v2 |
| 3. Entorno | 04/12/2026 | Python 3.13.18 (uv python pin 3.13); uv sync correcto: 69 paquetes; uv.lock generado | Humano: entorno |
| 4a. Cadena: tester | 04/12/2026 | 71 tests: 71 failed, 0 passed, 0 errores; existen las 4 pruebas de la rúbrica | Tester: fase roja |
| 4b. Cadena: desarrollador | 04/12/2026 | 1.er intento: 70 passed y 1 failed por un conflicto con el test de CA-35 (error del propio test), y la cadena paró. Tras corregir el test: 71 passed; mypy y Ruff sin errores | Tester: corrección CA-35 y Desarrollador: verde |
| 4c. Cadena: QA vuelta 1 | 04/12/2026 | KO: 1 KO (se guardaba al apagar la app, contra §6.12 y CA-50) y 3 WARNING | QA vuelta 1 |
| 4d. Bucle automático | 04/12/2026 | Vuelta 1: el desarrollador quita guardar() del lifespan → QA vuelta 2: OK con warnings (0 KO, 3 WARNING). Vuelta 3, decidida por el humano: el tester refuerza el test de CA-50 (W-1) → QA vuelta 3: OK (0 KO, 0 WARNING) | Desarrollador: corrección vuelta 1, QA vuelta 2, Tester: corrección vuelta 2 y QA vuelta 3 |
| 5. Decisiones del humano | 04/12/2026 | La cadena paró por un conflicto con el test de CA-35: es un error del test, se corrige y se continúa. WARNING de la vuelta 2: W-1 se corrige (vuelta 3); W-2 (parámetro id) y W-3 (mutación en el sitio) se aceptan | — |
| 6. Verificación final | 04/12/2026 | pytest: 71 passed; mypy sin errores (7 ficheros); Ruff check y format sin errores. Prueba automática contra el servidor real (uvicorn): 20 peticiones (altas válida e inválida, filtros por cargo y activo, detalle, 404, PUT, DELETE lógico, contratos, 409 con empleado de baja, vencidos=true/false), todas con el código esperado. Datos en app/db/empleados.json y recargados tras reiniciar el servidor (nuevo alta con id 3); fichero borrado y repo limpio; prueba manual del humano en /docs (Swagger UI): alta, listado con filtros y alta de contrato correctos | Entrega |
| R0. Ronda: arnés y decisiones | 06/12/2026 | Ajustes del arnés tras la revisión independiente y decisiones D30 a D33 en `docs/enunciado.md` (la D27 queda sustituida por la D30) | Arnés: ajustes tras la revisión independiente y Decisiones del humano: D30 a D33 tras la revisión y Decisiones del humano: D34 tras la verificación final |
| R1. Ronda: Arquitecto v3 | 06/12/2026 | 10 CA nuevos (CA-53 a CA-62, 62 en total) y 6 tareas nuevas (T-11 a T-16); D30 a D33 aplicadas y la D27 sustituida; 7 dudas nuevas (N-08 a N-14) revisadas y confirmadas por el humano; CA-60 ampliado con Infinity tras la parada del tester; D34: CA-63 a CA-67 y T-17, dudas N-15 a N-20 confirmadas por el humano (67 CA y 17 tareas en total) | Arquitecto v3 a v8 |
| R2a. Ronda: tester | 06/12/2026 | Ronda D30 a D33: 20 tests nuevos para CA-53 a CA-62; fallaban por aserción salvo el caso NaN de CA-60, que ya se cumplía, y CA-53/CA-54, que pueden pasar por azar (N-13). La cadena paró porque CA-60 no podía fallar y se amplió con Infinity (Arquitecto v5). Ronda D34: 5 tests nuevos (CA-63 a CA-67), los 5 en rojo por aserción. 98 tests en total | Tester: fase roja ronda 2 y Tester: fase roja D34 |
| R2b. Ronda: desarrollador | 06/12/2026 | T-11 a T-16: 93 passed estable, mypy y Ruff sin errores; la cadena paró porque ruff format fallaba en un bloque de docs/spec.md (Arquitecto v6). T-17: 98 passed, mypy y Ruff sin errores | Desarrollador: verde ronda 2 y Desarrollador: verde D34 |
| R2c. Ronda: QA | 06/12/2026 | QA vuelta 4: OK con warnings (0 KO, 3 WARNING: W-01 se mantiene, W-02 y W-03 se aceptan). QA vuelta 5: OK con warnings (0 KO, 1 WARNING aceptado). Sin vueltas de corrección | QA vuelta 4 y QA vuelta 5 |
| R3. Ronda: verificación final | 06/12/2026 | pytest: 98 passed; mypy y Ruff (check y format) sin errores; la mutación «<» → «<=» en vencidos hace fallar test_frontera_vencido_termina_hoy_es_vigente. API real con uvicorn: 3 ejecuciones de concurrencia (32 hilos, 1.200 POST a /empleados y /empleados/1/contratos) sin ningún 500: todas 201, JSON válido, sin ids repetidos, 601 empleados y 601 contratos guardados = respuestas 201, datos recargados tras reiniciar; salario_anual 1e999, NaN y -Infinity → 422; {"nombre": NaN} → 422; alta y GET normales correctos; app/db/ borrado y repo limpio | Entrega v2 |
| S0. Segunda revisión: D35 | 06/12/2026 | Decisión D35 en `docs/enunciado.md` tras la segunda revisión independiente (sustituto Unicode suelto → 422, nunca 500) y ajustes de este fichero | Decisiones del humano: D35 tras la segunda revisión |
| S1. Segunda ronda: Arquitecto v9 | 06/12/2026 | D35 aplicada: 6 CA nuevos (CA-68 a CA-73, 73 en total) y la tarea T-18 (18 en total); 5 dudas nuevas (N-21 a N-25) revisadas por el humano: N-21, N-23, N-24 y N-25 confirmadas, y N-22 corregida tras comprobar que Pydantic y EmailStr ya rechazan el sustituto, así que T-18 solo toca app/main.py | Arquitecto v9 y Arquitecto v10 |
| S2a. Segunda ronda: tester | 06/12/2026 | 10 tests nuevos para CA-68 a CA-73: 9 en rojo por aserción (500 en vez de 422) y el control del par válido de CA-68 en verde; los 98 existentes siguen pasando (108 en total). Corrección de la vuelta 6: W1 (el par válido se envía como escape JSON) y W2 (comprobación recursiva de que todas las cadenas de la respuesta se codifican en UTF-8); los tests de CA-72 y CA-73 pasan a test_contratos.py | Tester: fase roja D35 y Tester: corrección vuelta 6 |
| S2b. Segunda ronda: desarrollador | 06/12/2026 | T-18: el manejador del 422 pasa a texto las cadenas no codificables en UTF-8 (valores y claves); 108 passed, mypy y Ruff sin errores. Corrección de la vuelta 6: W3 (docstring del manejador y sustituir_no_finitos renombrada a sustituir_no_representables) | Desarrollador: verde D35 y Desarrollador: corrección vuelta 6 |
| S2c. Segunda ronda: QA | 06/12/2026 | QA vuelta 6: OK con warnings (0 KO, 3 WARNING: W1, W2 y W3, que el humano decide corregir). QA vuelta 7: OK con warnings (0 KO, 2 WARNING sobre la organización de los tests) | QA vuelta 6 y QA vuelta 7 |
| S3. Segunda ronda: verificación final | 06/12/2026 | pytest: 108 passed; mypy y Ruff (check y format) sin errores; la mutación «<» → «<=» en vencidos hace fallar test_frontera_vencido_termina_hoy_es_vigente. API real con uvicorn: \ud800 en nombre, email y cargo del alta, en cargo del PUT y en tipo de un contrato → 422 con JSON estándar y sin guardar nada; salario_anual NaN → 422; concurrencia (32 hilos, 1.200 POST): todas 201, sin ningún 500, JSON válido, sin ids repetidos, 601 empleados y 600 contratos guardados; datos recargados tras reiniciar (nueva alta con id 602); alta y GET normales correctos; app/db/ borrado y repo limpio | Entrega v3 |

## 6. Revisión independiente y ronda de correcciones

**Qué se hizo.** Tras la entrega, una sesión nueva de Claude Code, sin el contexto del desarrollo,
actuó como profesor: revisó el zip y el repositorio público y emitió hallazgos.

**Hallazgos que se corrigen y con qué decisión:**

| Hallazgo | Corrección |
|---|---|
| Escrituras concurrentes que pueden corromper el JSON o repetir ids | D30 |
| `salario_anual` infinito aceptado | D31 |
| Error 500 al enviar `NaN` | D32 |
| La frontera «termina hoy» del filtro `vencidos` no tiene test | D33 |
| Verificación final: con 32 hilos en Windows, `os.replace` fallaba a veces con `PermissionError` (3 de 3.600 POST con 500) | D34 |
| El prompt del desarrollador pedía `guardar()` tras el `yield`; los informes del QA no se conservaban; el paso 0 de este fichero citaba un commit inexistente | Arnés |
| Segunda revisión independiente: un sustituto Unicode suelto (`\ud800`) en un campo de texto daba 500 | D35 |
| Segunda revisión: `docs/flujo.md` seguía hablando de 29 decisiones y de D30 a D33 | Documentación |

**Hallazgos que no se corrigen y por qué:**

| Hallazgo | Motivo |
|---|---|
| Baja irreversible y email no único | El enunciado no lo pide; está fuera de alcance |
| `practicas` sin tilde | Es la D14: una convención para valores que viajan en JSON y en URL |
| Integridad de los datos al cargar y detalles menores | No compensan otra ronda |
| N-10: si falla el guardado tras los 5 reintentos, el cambio ya está en memoria | Solo ocurre si el disco falla de forma persistente; reestructurar las cuatro escrituras no compensa |
| Coerciones de Pydantic en modo laxo (`"30000"` o `true` como número) | Es el comportamiento por defecto de Pydantic v2 (D29) |
| `requirements.txt` incluye dependencias de desarrollo | Lo indica el README: se exporta con `uv export` para que pip instale también pytest, mypy y Ruff |
