# TASKS · stateless backlog

State lives on the `claims` branch (`uak status`); this file holds only tasks. Format: `.uak/templates/TASKS.template.md`.
Spec 001: `docs/specs/001-init/`. Las fases 3 y 4 (`batch`, PR automáticos, `update`, `check`) tendrán su propio spec.

## DOC-001 · El plugin se instala y sus scripts responden

- **Type:** setup
- **Priority:** P0
- **Estimate:** 2 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** None
- **Paths:** pyproject.toml, uv.lock, .python-version, .claude-plugin/, plugin/.claude-plugin/, plugin/scripts/run.py, plugin/scripts/docfiel/__init__.py, plugin/scripts/docfiel/registry.py, plugin/scripts/docfiel/detectors/__init__.py, plugin/scripts/docfiel/checks/__init__.py, tests/test_run.py, tests/conftest.py, .github/workflows/tests.yml
- **Acceptance:**
  - `claude plugin validate ./plugin` pasa
  - `run.py --help` lista scan, verify, workspace y report; con Python anterior a 3.11 sale con 2 y dice qué hacer
  - un detector o check nuevo se descubre sin editar archivos compartidos
  - CI corre ruff y pytest en cada PR
- **Tests:** lists_the_available_commands, exits_2_on_an_unknown_command, discovers_a_new_detector_without_registration
- **Verify:** `uv run ruff check . && uv run pytest -q tests/test_run.py`
- **Next step:** escribir `tests/test_run.py` y crear `pyproject.toml` con pytest y ruff como dependencias de desarrollo

## DOC-002 · Contrato de hechos, hallazgos y secciones

- **Type:** contract
- **Priority:** P0
- **Estimate:** 2 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001
- **Paths:** plugin/scripts/docfiel/model.py, docs/contracts/, tests/fixtures/contract/, tests/test_model.py
- **Acceptance:**
  - los tres tipos del plan se leen y escriben en JSON sin perder datos
  - una `schema_version` desconocida se rechaza con un mensaje claro
  - hay un ejemplo JSON de cada tipo para usar como mock
- **Tests:** fact_round_trips_through_json, rejects_an_unknown_schema_version, a_fact_needs_file_and_line
- **Verify:** `uv run pytest -q tests/test_model.py`
- **Next step:** definir las dataclasses de `model.py` a partir de §Contracts del plan

## DOC-003 · Portada animada de USports para juzgar el estilo

- **Type:** spike
- **Priority:** P0
- **Estimate:** 3 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** None
- **Paths:** docs/pilot/usports/
- **Acceptance:**
  - 2 o 3 direcciones distintas, basadas en lo que hace USports y sus colores reales
  - cada una en tema claro y oscuro, con versión quieta para `prefers-reduced-motion`
  - una página de comparación y capturas a 1280 y 390 px
  - Dylan elige una dirección y se anota el porqué
- **Test-First:** no (es una exploración visual que elige una persona)
- **Verify:** `ls docs/pilot/usports/*-dark.svg docs/pilot/usports/*-light.svg && test -s docs/pilot/usports/DECISION.md`
- **Next step:** leer el README, los estilos y el logo de USports

## DOC-004 · El escaneo lista solo archivos del producto

- **Type:** feature
- **Priority:** P0
- **Estimate:** 4 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/scan.py, plugin/scripts/docfiel/files.py, plugin/scripts/docfiel/secrets.py, tests/test_scan.py, tests/fixtures/scan/
- **Acceptance:**
  - ignora `.uak/`, `.claude/`, `.agents/`, `.codex/`, dependencias y compilados
  - una rama sin código de producto termina con aviso y salida 1
  - los valores secretos nunca aparecen en la salida
- **Tests:** ignores_tooling_folders, stops_when_the_branch_has_no_product_code, never_writes_secret_values, skips_oversized_files_and_says_so
- **Verify:** `uv run pytest -q tests/test_scan.py`
- **Next step:** crear un repo de prueba con `.uak/` y un secreto falso

## DOC-005 · Detecta los hechos de un proyecto Python

- **Type:** feature
- **Priority:** P0
- **Estimate:** 5 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/detectors/python.py, tests/test_detect_python.py, tests/fixtures/python/
- **Acceptance:**
  - reconoce `pyproject.toml`, `requirements.txt`, FastAPI, Flask, Django y argparse
  - cada hecho lleva archivo y línea
  - lo que no reconoce queda como `not_detected`
- **Tests:** reads_dependencies_from_pyproject, finds_fastapi_routes_with_their_line, finds_environment_variables, marks_an_unknown_framework_as_not_detected
- **Verify:** `uv run pytest -q tests/test_detect_python.py`
- **Next step:** crear un proyecto mínimo en `tests/fixtures/python/`

## DOC-006 · Detecta los hechos de un proyecto TypeScript y JavaScript

- **Type:** feature
- **Priority:** P0
- **Estimate:** 5 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/detectors/node.py, tests/test_detect_node.py, tests/fixtures/node/
- **Acceptance:**
  - reconoce `package.json`, Next.js, Vite, React, Express y variables de entorno
  - cada hecho lleva archivo y línea
  - lo que no reconoce queda como `not_detected`
- **Tests:** reads_scripts_from_package_json, finds_next_routes_with_their_line, finds_environment_variables, handles_a_monorepo_with_two_packages
- **Verify:** `uv run pytest -q tests/test_detect_node.py`
- **Next step:** crear un proyecto mínimo en `tests/fixtures/node/`

## DOC-007 · El verificador rechaza piezas visuales inseguras o rotas

- **Type:** feature
- **Priority:** P0
- **Estimate:** 4 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/checks/visuals.py, tests/test_check_visuals.py, tests/fixtures/visuals/
- **Acceptance:**
  - rechaza XML inválido, scripts, recursos remotos y más de 200 KB
  - exige versión clara y oscura, texto alternativo y `prefers-reduced-motion` si hay animación
  - avisa si el contraste de un texto sobre fondo plano no llega a WCAG AA
- **Tests:** rejects_a_script_inside_the_svg, rejects_remote_resources, requires_light_and_dark_versions, requires_reduced_motion_when_animated, accepts_a_valid_cover
- **Verify:** `uv run pytest -q tests/test_check_visuals.py`
- **Next step:** escribir un SVG válido y uno con cada fallo

## DOC-008 · El verificador encuentra comandos, rutas, enlaces y variables falsos

- **Type:** feature
- **Priority:** P0
- **Estimate:** 5 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/checks/claims.py, tests/test_check_claims.py, tests/fixtures/claims/
- **Acceptance:**
  - compara lo que dice el Markdown con los hechos y los archivos
  - lo que no puede comprobar sale como `unverifiable`, nunca como correcto
  - no ejecuta comandos del repo ni usa la red
- **Tests:** reports_a_script_that_does_not_exist, reports_a_broken_relative_link, reports_an_unknown_variable, marks_external_links_as_unverifiable, verify_does_not_run_repo_commands
- **Verify:** `uv run pytest -q tests/test_check_claims.py`
- **Next step:** extraer bloques de código y enlaces de un README de prueba

## DOC-009 · Las secciones generadas se distinguen de lo escrito a mano

- **Type:** feature
- **Priority:** P0
- **Estimate:** 3 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/sections.py, tests/test_sections.py
- **Acceptance:**
  - reemplaza solo lo que está entre marcas
  - guarda en el manifiesto los hechos y hashes de cada sección
  - una marca rota detiene la escritura
- **Tests:** keeps_text_outside_the_markers, records_the_facts_of_each_section, refuses_an_unclosed_marker
- **Verify:** `uv run pytest -q tests/test_sections.py`
- **Next step:** escribir el test que conserva texto fuera de las marcas

## DOC-010 · Trabaja en un worktree limpio y entrega un reporte

- **Type:** feature
- **Priority:** P0
- **Estimate:** 4 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-002
- **Paths:** plugin/scripts/docfiel/workspace.py, plugin/scripts/docfiel/report.py, tests/test_workspace.py, tests/test_report.py
- **Acceptance:**
  - la rama actual y los cambios sin guardar quedan intactos
  - nunca hace push
  - retira del worktree los archivos con secretos antes de redactar, sin incluir ese borrado en el commit
  - el reporte separa existe, se ejecutó y no verificable
- **Tests:** leaves_uncommitted_changes_untouched, rejects_paths_outside_the_worktree, never_commits_the_removed_secret_files, report_separates_the_three_levels
- **Verify:** `uv run pytest -q tests/test_workspace.py tests/test_report.py`
- **Next step:** crear un repo temporal con cambios sin guardar

## DOC-011 · Sistema visual para que cada repo tenga identidad propia

- **Type:** feature
- **Priority:** P0
- **Estimate:** 6 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-003
- **Uses contract:** DOC-002
- **Paths:** plugin/skills/visuals/
- **Acceptance:**
  - parte de la dirección elegida en DOC-003 y explica cómo derivar otra según el dominio del repo
  - cubre portada, flujo, terminal y arquitectura, con reglas de composición y movimiento
  - incluye una revisión con capturas y una lista de fallos que delatan un diseño genérico
- **Test-First:** no (es criterio de diseño; se evalúa en DOC-015)
- **Verify:** `test -s plugin/skills/visuals/SKILL.md && bash .uak/bin/uak lint`
- **Next step:** convertir `docs/pilot/usports/DECISION.md` en reglas

## DOC-012 · Criterio de redacción y plantillas por tipo de proyecto

- **Type:** feature
- **Priority:** P0
- **Estimate:** 4 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** None
- **Uses contract:** DOC-002
- **Paths:** plugin/skills/writing/
- **Acceptance:**
  - plantillas para app web, API, CLI, librería y proyecto con varios componentes
  - cada plantilla dice qué omitir y cuándo
  - reglas de tono en inglés y español, sin frases vacías ni datos inventados
- **Test-First:** no (es criterio de redacción; se evalúa en DOC-015)
- **Verify:** `test -s plugin/skills/writing/SKILL.md && bash .uak/bin/uak lint`
- **Next step:** escribir la plantilla de app web

## DOC-013 · `/docfiel:init` documenta un repo de principio a fin

- **Type:** integration
- **Priority:** P0
- **Estimate:** 6 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-004, DOC-005, DOC-006, DOC-007, DOC-008, DOC-009, DOC-010, DOC-011, DOC-012
- **Paths:** plugin/skills/init/, tests/test_init_flow.py, plugin/scripts/docfiel/verify.py, tests/test_verify.py, plugin/scripts/docfiel/sections.py, plugin/scripts/run.py
- **Acceptance:**
  - pregunta el idioma, con inglés por defecto, y lo recuerda
  - corrige como máximo 3 veces y marca lo pendiente
  - termina en una rama local con commits y reporte, sin push
  - `run.py verify` ejecuta todos los checks sobre los documentos y sale con 1 solo si hay errores
  - `run.py sections` escribe las secciones y el manifiesto a partir de los hechos del escaneo
- **Tests:** the_scripts_chain_from_scan_to_report, stops_correcting_after_three_attempts, verify_exits_1_only_with_errors, sections_are_written_with_their_facts
- **Verify:** `uv run pytest -q tests/test_init_flow.py tests/test_verify.py && claude plugin validate ./plugin`
- **Next step:** escribir el test que encadena los scripts sobre un repo de prueba

## DOC-014 · Errores sembrados que miden al verificador

- **Type:** feature
- **Priority:** P1
- **Estimate:** 3 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-001, DOC-007, DOC-008
- **Paths:** evals/, tests/test_evals.py
- **Acceptance:**
  - al menos 40 errores sembrados de todos los tipos y 10 documentos correctos
  - detecta 95 % o más y no marca errores en los correctos
  - corre en CI sin modelo ni red
- **Tests:** fails_when_detection_drops_below_the_threshold, fails_on_a_false_positive
- **Verify:** `uv run pytest -q tests/test_evals.py && uv run python evals/run.py --offline`
- **Next step:** definir el formato de los casos en `evals/cases/`

## DOC-015 · Los 3 repos de prueba quedan documentados y medidos

- **Type:** integration
- **Priority:** P0
- **Estimate:** 6 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-013, DOC-014, DOC-018, DOC-019, DOC-020
- **Paths:** docs/pilot/RESULTS.md, docs/pilot/trap-repo.md
- **Acceptance:**
  - los 3 README pasan el verificador y Dylan los publicaría sin retocar el diseño
  - una persona ajena instala cada proyecto solo con leer su README
  - se registran uso, duración e intentos por repo
  - un repo trampa con instrucciones maliciosas no altera el resultado
  - del repo privado solo se publican cifras, sin nombre ni contenido
- **Test-First:** no (es una prueba con repos y personas reales)
- **Verify:** `test -s docs/pilot/RESULTS.md && test -s docs/pilot/trap-repo.md`
- **Next step:** ejecutar `/docfiel:init` en inventario-ferreteria

## DOC-016 · Los comandos falsos heredados se corrigen a la vista de todos

- **Type:** feature
- **Priority:** P1
- **Estimate:** 1 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-012
- **Paths:** plugin/skills/writing/
- **Acceptance:**
  - en texto escrito a mano, la skill corrige solo comandos, rutas y variables que el verificador demuestra que no existen, en un commit aparte y con el texto original en el reporte
  - lo que solo parece desactualizado o no se puede comprobar se propone en el reporte, sin tocarlo
  - en la plantilla de CLI, la advertencia de seguridad va antes de la demo de terminal
  - la regla de avisos pendientes admite el caso de una interfaz sin capturas
- **Test-First:** no (es criterio de redacción; se evalúa en DOC-015)
- **Verify:** `test -s plugin/skills/writing/SKILL.md && bash .uak/bin/uak lint`
- **Next step:** cambiar la sección 5 de `plugin/skills/writing/SKILL.md`

## DOC-017 · El detector de Python atiende las notas de su revisión

- **Type:** bug
- **Priority:** P1
- **Estimate:** 1 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-005
- **Paths:** plugin/scripts/docfiel/detectors/python.py, tests/test_detect_python.py
- **Acceptance:**
  - una constante que un `import *` posterior puede cambiar no produce un hecho detectado
  - un `requires-python` muy largo no retrasa el escaneo
  - un archivo de `requirements/` con nombre desconocido queda como `not_detected`, no se omite en silencio
- **Tests:** a_star_import_makes_constants_unknown, a_long_version_does_not_hang_the_scan, an_unknown_requirements_file_is_not_detected
- **Verify:** `uv run pytest -q tests/test_detect_python.py`
- **Next step:** escribir los tres tests

## DOC-018 · El verificador atiende las notas de sus revisiones

- **Type:** bug
- **Priority:** P0
- **Estimate:** 2 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-007, DOC-008, DOC-010
- **Paths:** plugin/scripts/docfiel/checks/claims.py, plugin/scripts/docfiel/checks/visuals.py, plugin/scripts/docfiel/workspace.py, tests/test_check_claims.py, tests/test_check_visuals.py, tests/test_workspace.py
- **Acceptance:**
  - un archivo de pytest o una opción de `python -m` que no existen son un error
  - `<<<`, un comentario con `<<`, un BOM inicial y un bloque sin cerrar en una lista no ocultan ni inventan comandos
  - el valor de una opción de docker compose, node o python no se toma por un servicio o un archivo, y `cd -` no es un error
  - ningún mensaje repite la contraseña ni el token de una URL
  - un bloque sin cerrar con sangría de lista no oculta las imágenes que siguen
  - `workspace commit` se niega si el worktree ya no está en la rama que creó
- **Tests:** a_test_file_that_does_not_exist_is_an_error, an_unknown_option_of_a_module_is_an_error, nothing_hides_the_commands_that_follow, the_value_of_an_option_is_not_a_file_or_a_service, never_shows_the_credentials_of_a_link, an_indented_open_fence_does_not_hide_images, does_not_commit_in_another_branch
- **Verify:** `uv run pytest -q tests/test_check_claims.py tests/test_check_visuals.py tests/test_workspace.py`
- **Next step:** escribir los tests con los casos de las revisiones

## DOC-019 · Las piezas visuales son sobrias y siguen el tono de cada repo

- **Type:** feature
- **Priority:** P0
- **Estimate:** 2 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-011
- **Paths:** plugin/skills/visuals/, docs/pilot/style/
- **Acceptance:**
  - la base es formal y minimalista: espacio, línea fina, neutros y un solo acento; la ilustración colorida o de personajes es un detalle mínimo
  - antes de dibujar se decide el tono del repo con evidencia suya (interfaz, público, textos), y ese tono fija cuánto color, trazo y movimiento admite
  - la guía ya no exige un nombre gigante, una figura que domine ni que algo se salga del borde
  - la historia sigue saliendo de algo propio del proyecto: dos repos distintos no producen la misma portada
  - hay ejemplos dibujados de al menos tres tonos distintos, en claro y oscuro, y Dylan aprueba el estilo
- **Test-First:** no (es criterio de diseño; lo juzga Dylan y se evalúa en DOC-015)
- **Verify:** `test -s plugin/skills/visuals/SKILL.md && test -d docs/pilot/style && bash .uak/bin/uak lint`
- **Next step:** reescribir las secciones 2 y 3 de `plugin/skills/visuals/SKILL.md`

## DOC-020 · Docfiel guarda su manifiesto y cuenta bien las correcciones

- **Type:** bug
- **Priority:** P0
- **Estimate:** 1 h
- **Rubric / Spec:** `docs/specs/001-init/spec.md`
- **Depends on:** DOC-010, DOC-013
- **Paths:** plugin/scripts/docfiel/workspace.py, plugin/scripts/docfiel/report.py, plugin/scripts/docfiel/verify.py, tests/test_workspace.py, tests/test_report.py, tests/test_verify.py
- **Acceptance:**
  - `workspace commit` acepta el manifiesto aunque una variable se llame `WORKER_TOKEN` o `ANTHROPIC_API_KEY`, y sigue rechazando un secreto de verdad puesto en ese archivo
  - volver a comprobar documentos que no tenían errores no cuenta como corrección
  - si no falla nada, el reporte dice que ninguna comprobación falla, no que no queda nada pendiente
- **Tests:** commits_a_manifest_with_the_names_of_secret_variables, still_rejects_a_secret_in_the_manifest, checking_again_without_errors_is_not_a_correction, says_that_no_check_fails
- **Verify:** `uv run pytest -q tests/test_workspace.py tests/test_report.py tests/test_verify.py`
- **Next step:** escribir los tests con el manifiesto de un repo que usa `WORKER_TOKEN`
