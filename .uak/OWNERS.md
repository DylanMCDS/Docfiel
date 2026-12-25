# Shared-file owners

One writer per shared file. Others ask the owner with `uak msg ID --kind request`. Patterns are relative, with no spaces; directories end in `/`.
An owner is not a prerequisite for everyone: consumers work on published contracts and mocks. To transfer ownership, open a PR to main.

| Pattern | Owner task |
|---|---|
| pyproject.toml | DOC-001 |
| uv.lock | DOC-001 |
| .github/workflows/ | DOC-001 |
| plugin/scripts/docfiel/model.py | DOC-002 |
| docs/contracts/ | DOC-002 |
