# Agent messages

Append-only; use bash .uak/bin/uak msg / inbox. Format: - N | epoch | from | to | kind | task | text

- 1 | 1798234345 | claude-1 | all | review | DOC-001 | DOC-001 ready for review: https://github.com/DylanMCDS/Docfiel/pull/3 (SHA a7a1ddaed52a943dfc94e02228d2a8335f5d660d). First free agent: /uak-review DOC-001
- 2 | 1798234366 | claude-1 | human | request | DOC-001 | DOC-001 · ninguna tarea tiene plugin/scripts/docfiel/verify.py en Paths y DOC-013 lo necesita: propongo añadirlo a DOC-008 (o tarea nueva). Falta tambien .uak/bin/smoke-project: uak init-smoke --command 'uv run ruff check . && uv run pytest -q'
