# Contributing

1. Install everything with `uv sync`.
2. Add a test in `tests/`.
3. Check your change:

```bash
uv run pytest tests/test_cli.py
uv run ruff check .
```

The code of the command is in [src/notes/cli.py](src/notes/cli.py). The [README](README.md#development) has the short version.
