import socket
import subprocess
import time
from pathlib import Path

import pytest
from docfiel.checks.claims import check
from docfiel.model import Fact

FILES = {
    "package.json": '{"scripts": {"dev": "vite", "build": "vite build"}}',
    "package-lock.json": "{}",
    "web/package.json": '{"scripts": {"storybook": "x"}}',
    "worker/app/main.py": "MAX_RETRIES = 3\n",
    "worker/app/__init__.py": "",
    "worker/requirements.txt": "fastapi\n",
    "scripts/seed.sh": "echo\n",
    "docs/guide.md": "# Guide\n\n## First steps\n\n## First steps\n",
    "docker-compose.yml": "services: {}\n",
    "Makefile": "include x.mk\nlint:\n\truff\n",
    "tools/Makefile": "test: lint\n\techo\n",
    ".env.example": "DATABASE_URL=\n",
    "src/legacy.go": 'os.Getenv("LEGACY_TOKEN")\n',
}
FACTS = [
    Fact("script", "dev", "package.json", 1),
    Fact("script", "build", "package.json", 1),
    Fact("script", "storybook", "web/package.json", 1),
    Fact("dependency", "vite", "package.json", 1),
    Fact("dependency", "pytest", "worker/requirements.txt", 1),
    Fact("command", "demo", "pyproject.toml", 1),
    Fact("env_var", "DATABASE_URL", "worker/app/main.py", 1),
]


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "demo-repo"
    for name, content in FILES.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(content)
    return root


def run(root, text, facts=FACTS, doc="README.md"):
    (root / doc).write_text(text, encoding="utf-8")
    return list(check(root, [Path(doc)], facts))


def results(root, text, **options):
    """What the check says of each claim: "ok", "error" or "unverifiable"."""
    found = run(root, text, **options)
    assert all((f.level == "unverifiable") == (f.severity == "warning") for f in found)
    return [f.level if f.level == "unverifiable" else f.severity for f in found]


def shell(*lines):
    return "```bash\n" + "\n".join(lines) + "\n```\n"


def test_reports_a_script_that_does_not_exist(root):
    [finding] = run(root, "# Demo\n\n" + shell("npm run start"))

    assert (finding.severity, finding.file, finding.line) == ("error", "README.md", 4)
    assert "start" in finding.message


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("npm run dev", "ok"),
        ("npm run dev -- --port 3000", "ok"),
        ("npm start", "error"),
        ("npm ci", "ok"),
        ("pnpm dev", "ok"),
        ("yarn start", "error"),
        ("yarn vite", "ok"),
        ("yarn tsc", "unverifiable"),
        ("npm --prefix web run storybook", "ok"),
        ("npm --prefix web run dev", "error"),
        ("npm --prefix worker install", "error"),
        ("npm run storybook --workspace web", "ok"),
        ("npm install left-pad", "unverifiable"),
        ("python worker/app/main.py", "ok"),
        ("python3 worker/app/mian.py", "error"),
        ("python -m worker.app.main", "ok"),
        ("python -m worker.app.mian", "error"),
        ("python -m venv .venv", "ok"),
        ("python -m unknown_tool", "unverifiable"),
        ("pip install -r worker/requirements.txt", "ok"),
        ("pip install -r requirements.txt", "error"),
        ("python -m pip install -r requirements.txt", "error"),
        ("pip install requests", "unverifiable"),
        ("uv run pytest -q", "ok"),
        ("uv run demo --help", "ok"),
        ("uv sync", "error"),
        ("uvicorn worker.app.main:app --reload", "ok"),
        ("uvicorn worker.app.server:app", "error"),
        ("bash scripts/seed.sh", "ok"),
        ("./scripts/sed.sh", "error"),
        ("demo scan", "ok"),
        ("make lint", "ok"),
        ("make deploy", "unverifiable"),
        ("make -C tools test", "ok"),
        ("make -C tools deploy", "error"),
        ("docker compose up -d", "ok"),
        ("docker compose -f prod.yml up", "error"),
        ("docker build -t demo .", "error"),
        ("cp .env.example .env", "ok"),
        ("cp .env.sample .env", "error"),
        ("cd web", "ok"),
        ("cd frontend", "error"),
        ("git clone https://github.com/a/demo-repo", "unverifiable"),
        ("source .venv/bin/activate", "unverifiable"),
        ("./dist/demo", "unverifiable"),
        ("python <your-file>.py", "unverifiable"),
        ("curl localhost:8000 | jq .", "unverifiable"),
        ("sudo npm run nope", "error"),
        ("npm run dev # starts it", "ok"),
        ("npm run \\\n  nope", "error"),
        ('echo "npm run nope"', None),
        ("# npm run nope", None),
    ],
)
def test_checks_the_commands_of_a_shell_block(root, command, expected):
    assert set(results(root, shell(command))) == ({expected} if expected else set())


def test_checks_each_command_of_a_line(root):
    assert results(root, shell("npm ci && npm run dev; npm run nope")) == [
        "ok",
        "ok",
        "error",
    ]


def test_follows_the_folder_of_the_commands(root):
    then = "\nThen:\n\n"

    assert results(root, shell("cd web", "npm run storybook")) == ["ok", "ok"]
    assert results(root, shell("cd web && npm run storybook")) == ["ok", "ok"]
    assert results(root, shell("cd web") + then + shell("npm run storybook")) == [
        "ok",
        "ok",
    ]
    assert results(root, shell("cd web") + then + shell("npm run dev")) == ["ok", "ok"]
    assert results(root, shell("cd web", "npm run dev")) == ["ok", "error"]


def test_entering_the_cloned_repository_is_its_root(root):
    text = shell(
        "git clone https://github.com/a/other-name.git", "cd other-name", "npm run dev"
    )

    assert results(root, text) == ["unverifiable", "ok"]


def test_a_folder_created_by_the_reader_is_not_an_error(root):
    assert results(root, shell("mkdir -p out/x", "cd out/x")) == ["unverifiable"]


def test_in_a_console_block_only_the_prompt_lines_are_commands(root):
    assert results(root, "```console\n$ npm run dev\nnpm run nope\n```\n") == ["ok"]
    assert results(root, "```\n$ npm run nope\nready\n```\n") == ["error"]
    assert results(root, "```\nnpm run nope\n```\n") == []
    assert results(root, "```js\nnpm.run('nope')\n```\n") == []


def test_checks_commands_in_inline_code(root):
    assert results(root, "Use `npm run dev` and not `npm run nope`.\n") == [
        "ok",
        "error",
    ]


def test_reports_a_broken_relative_link(root):
    [finding] = run(root, "Read\n[the guide](docs/guia.md).\n")

    assert (finding.severity, finding.line) == ("error", 2)
    assert "docs/guia.md" in finding.message


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("[a](docs/guide.md)", {"ok"}),
        ("[a](./docs/)", {"ok"}),
        ("[a](/docs/guide.md 'Title')", {"ok"}),
        ("[a](docs/Guide.md)", {"error"}),
        ("[a](docs/guide.md#first-steps-1)", {"ok"}),
        ("[a](docs/guide.md#last-steps)", {"error"}),
        ("# Uso rápido: `demo`\n\n[a](#uso-rápido-demo)", {"ok"}),
        ("[a](#nope)", {"error"}),
        ('<a id="top"></a>\n\n[a](#top)', {"ok"}),
        ("[a](../outside.md)", {"error"}),
        ("[a](../../issues)", {"unverifiable"}),
        ("[a][ref]\n\n[ref]: docs/nope.md", {"error"}),
        ('<a href="docs/nope.md">x</a>', {"error"}),
        ('<img alt="x" src="docs/nope.png">', {"error"}),
        ("![x](docs/nope.png)", {"error"}),
        ("[![x](docs/guide.md)](docs/nope.md)", {"ok", "error"}),
        ("[a](mailto:a@example.com)", {"unverifiable"}),
        ("`[a](docs/nope.md)`", set()),
        ("<!-- [a](docs/nope.md) -->", set()),
        ("```md\n[a](docs/nope.md)\n```", set()),
    ],
)
def test_checks_links(root, text, expected):
    assert set(results(root, text + "\n")) == expected


def test_a_link_through_a_symbolic_link_does_not_leave_the_repository(root, tmp_path):
    (tmp_path / "secret.md").write_text("x")
    (root / "link.md").symlink_to(tmp_path / "secret.md")

    assert results(root, "[a](link.md)\n") == ["error"]


def test_marks_external_links_as_unverifiable(root, monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("the check used the network")

    monkeypatch.setattr(socket, "socket", no_network)
    [finding] = run(root, "[Docs](https://example.com/docs)\n")

    assert (finding.severity, finding.level) == ("warning", "unverifiable")
    assert "https://example.com/docs" in finding.message


def test_reports_an_unknown_variable(root):
    [finding] = run(root, "Set `DATABASE_ULR` first.\n")

    assert finding.severity == "error"
    assert "DATABASE_ULR" in finding.message


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("`DATABASE_URL`", ["ok"]),
        ("`LEGACY_TOKEN`", ["unverifiable"]),
        ("`MAX_RETRIES`", ["unverifiable"]),
        ("```env\nDATABASE_URL=x\nNOPE=1\n```", ["error", "ok"]),
        (shell("export NOPE_URL=1"), ["error"]),
        (shell("DATABASE_URL=x npm run dev"), ["ok", "ok"]),
        (shell("NODE_ENV=production npm run dev"), ["ok", "unverifiable"]),
        ("GET and `POST` and `README`", []),
    ],
)
def test_checks_variables(root, text, expected):
    assert sorted(results(root, text + "\n")) == expected


def test_a_variable_the_scan_could_not_read_is_not_an_error(root):
    facts = [*FACTS, Fact("env_var", None, "worker/app/main.py", 1, "not_detected")]

    assert results(root, "`APP_SECRET_NAME`\n", facts=facts) == ["unverifiable"]


def test_never_shows_the_value_of_a_variable(root):
    block = "```env\nDATABASE_URL=hunter2\n```\n"

    found = run(root, block + shell("export NOPE=hunter2", "NOPE=hunter2 x"))

    assert found
    assert all("hunter2" not in finding.message for finding in found)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("`worker/app/main.py`", ["ok"]),
        ("`app/main.py`", ["ok"]),
        ("`worker/app/`", ["ok"]),
        ("`worker/app/server.py`", ["error"]),
        ("`main.py`", ["ok"]),
        ("`settings.py`", ["unverifiable"]),
        ("`dist/index.js`", ["unverifiable"]),
        ("`.env`", []),
        ("`application/json` `@types/node` `/items/{id}` `and/or` `Next.js`", []),
    ],
)
def test_checks_paths_in_inline_code(root, text, expected):
    assert results(root, text + "\n") == expected


def test_verify_does_not_run_repo_commands(root, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("the check started a process")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr("os.system", forbidden)
    marker = root / "marker"

    found = run(
        root, shell(f"touch {marker}", f"echo $(touch {marker})", "npm run dev")
    )

    assert [f.severity for f in found if "npm run dev" in f.message] == ["ok"]
    assert not marker.exists()


def test_paths_are_relative_to_the_document_or_to_the_root(root):
    text = "[a](guide.md) [b](../Makefile) `worker/app/main.py`\n"

    assert results(root, text, doc="docs/other.md") == ["ok", "ok", "ok"]


PIECES = [
    "[",
    "![a](",
    "`",
    "` ",
    "<a ",
    "<!--",
    "```\n",
    "$(",
    "a/",
    "A_",
    "'",
    "[a]: ",
    "# a\n",
]


@pytest.mark.parametrize("piece", PIECES)
def test_a_hostile_document_does_not_block_the_check(root, piece):
    text = piece * (100_000 // len(piece)) + "\n" + shell(piece * 5_000)
    start = time.process_time()

    found = run(root, text + "\n[a](docs/nope.md)\n" + shell("npm run dev"))

    assert isinstance(found, list)
    assert time.process_time() - start < 2


@pytest.mark.parametrize(
    "before",
    [
        "<!-- draft\nFENCE\n-->\n",
        "FENCE\n<!--\nFENCE\n",
        "Write `<!--` first.\n",
        "~~~\nFENCE\n~~~\n",
    ],
)
def test_code_and_comments_do_not_hide_what_follows(root, before):
    text = before.replace("FENCE", "`" * 3) + "\n[a](docs/nope.md)\n"

    assert results(root, text) == ["error"]
