@AGENTS.md

## Notas para Claude Code

- Los subagentes están en `.claude/agents/` y los permisos en `.claude/settings.json`. Los permisos
  imponen de verdad parte de las reglas de `AGENTS.md`: por ejemplo, ningún agente puede instalar
  paquetes ni leer `.env`.
- Para lanzar un subagente, el humano lo nombra en su mensaje («lanza el subagente arquitecto…»).
  Encadena tester → desarrollador → qa-tester solo cuando el humano lo pida, en ese orden. Ante un KO
  del QA, corrige en bucle automático (máximo 3 vueltas); en cualquier otro problema, para. Las
  condiciones están en «Subagentes y orquestación» de `AGENTS.md`.
