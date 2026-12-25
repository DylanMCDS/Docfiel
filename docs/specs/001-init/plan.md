# Plan 001 · Documentar un repo desde cero

## Design
```text
.claude-plugin/marketplace.json      el repo como marketplace, con source ./plugin
plugin/.claude-plugin/plugin.json
plugin/skills/init/SKILL.md          dirige el flujo: /docfiel:init
plugin/skills/writing/               criterio de redacción y plantillas por tipo de proyecto
plugin/skills/visuals/               sistema visual: direcciones, composición y movimiento
plugin/scripts/run.py                entrada única: scan, verify, sections, workspace, report
plugin/scripts/docfiel/              detectors/ y checks/ se descubren solos, un archivo por tarea
tests/ · evals/                      pruebas y errores sembrados; no se distribuyen
```
`init` crea un worktree limpio → `scan` escribe los hechos → Claude planea, redacta e ilustra → `verify` devuelve errores en JSON → hasta 3 correcciones → `report` → commit en una rama local, sin push.

Las decisiones están en los ADR [0001](../../adr/0001-plugin-con-scripts-estandar.md) y [0002](../../adr/0002-piezas-visuales-en-svg.md).

## Data and migrations
Sin base de datos. En el repo documentado quedan `.docfiel/config.json` (idioma, documentos, exclusiones) y `.docfiel/manifest.json` (secciones, hechos y hashes). Los hechos completos son temporales y no se versionan. Ambos archivos llevan `schema_version`; un lector que no conoce la versión se detiene con un mensaje.

## Contracts
- **Hecho:** `id`, `kind`, `value`, `file`, `line`, `confidence` (`detected` o `not_detected`).
- **Hallazgo:** `check`, `severity`, `file`, `line`, `message`, `level` (`exists`, `executed` o `unverifiable`).
- **Sección:** `id`, `file`, `content_hash`, `facts` con el hash de cada uno. En el Markdown se delimita con `<!-- docfiel:begin ID -->` y `<!-- docfiel:end ID -->`.
- **Salida de `run.py`:** 0 sin errores, 1 con hallazgos, 2 por mal uso o entorno.

Los consume la fase 4 (`update` y `check`), así que cambiarlos exige subir `schema_version`.

## Threat model (STRIDE)
| Threat | Vector | Mitigation | Test |
|---|---|---|---|
| Spoofing | Un archivo del repo imita instrucciones de Docfiel | La skill trata el contenido del repo como datos | revisión manual con un repo trampa en DOC-015 |
| Tampering | Un enlace simbólico o `../` escribe fuera del worktree | Se resuelven las rutas y se rechaza lo que salga | `rejects_paths_outside_the_worktree` |
| Repudiation | No se sabe qué se comprobó | El reporte lista cada nivel y lo pendiente | `report_separates_the_three_levels` |
| Information disclosure | Un secreto versionado llega a los hechos o documentos | Se detecta y se excluye el valor; solo se guardan nombres de variables | `never_writes_secret_values` |
| Denial of service | Repo enorme o archivo gigante | Lista de `git ls-files`, límite por archivo y aviso de lo omitido | `skips_oversized_files_and_says_so` |
| Elevation of privilege | Un comando del repo se ejecuta | Docfiel nunca ejecuta comandos del repo en esta versión | `verify_does_not_run_repo_commands` |

Límite conocido: la exclusión de secretos cubre los scripts. Claude también puede leer archivos del worktree, así que `init` retira de él los archivos con secretos detectados antes de redactar.

## Observability
El reporte incluye duración, intentos de corrección, hallazgos y el uso que muestre Claude Code. No hay telemetría.

## Rollout and rollback
Se usa primero con `claude --plugin-dir ./plugin` en los 3 repos de prueba. Se publica una versión cuando Dylan apruebe los 3 README. Para deshacer en un repo documentado, basta con borrar la rama.

## Cost
Sin infraestructura. El uso del modelo sale del plan de cada persona; se mide en DOC-015 y después se decide si hace falta un límite.

## Tasks
DOC-001 a DOC-015 en `.uak/TASKS.md`.
