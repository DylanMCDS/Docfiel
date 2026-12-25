# notes

Saves short notes from the terminal and finds them by tag.

## Installation

You need Python 3.11 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

## Usage

```console
$ uv run notes "Buy bread" --tag home
$ uv run notes --json --limit 5
```

The notes are files in the folder of `NOTES_DIR`. All the options are in the [usage guide](docs/usage.md#options).

## Development

```bash
make test
make lint
```

Before a change, read [CONTRIBUTING.md](CONTRIBUTING.md).
