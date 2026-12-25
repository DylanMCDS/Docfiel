# Usage guide

## Options

| Option | Effect |
|---|---|
| `--tag` | Label of the note |
| `--json` | Prints JSON |
| `--limit` | How many notes to show |

```bash
uv run notes --tag work
uv run python -m notes --limit 3
```

## Backup

`scripts/backup.sh` packs the folder of `NOTES_DIR`:

```bash
NOTES_DIR=~/notes bash scripts/backup.sh
```

The editor comes from `NOTES_EDITOR`, read in `src/notes/store.py`.
