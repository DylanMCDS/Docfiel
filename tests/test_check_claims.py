import json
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
    assert results(root, "```\nnpm run nope\nready in 3 s\n```\n") == ["error"]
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


def test_reads_a_block_inside_a_quote(root):
    text = (
        "> "
        + "`" * 3
        + "bash\n> npm run dev\n> npm run nope\n> "
        + "`" * 3
        + "\n\n[a](docs/nope.md)\n"
    )

    assert results(root, text) == ["ok", "error", "error"]


@pytest.mark.parametrize("code", ["$ make", "$ ", "$  npm", "npm ", "make\t"])
def test_a_lone_program_in_inline_code_claims_nothing(root, code):
    assert results(root, f"Run `{code}` now\n") == []


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("demo --json", "ok"),
        ("demo scan --json=x --help", "ok"),
        ("demo --nope", "error"),
        ("uv run demo --nope", "error"),
        ("python worker/app/main.py --json", "ok"),
        ("python worker/app/main.py --nope", "error"),
        ("python worker/app/__init__.py --json", "unverifiable"),
    ],
)
def test_checks_the_options_of_the_programs_of_the_project(root, command, expected):
    facts = [*FACTS, Fact("option", "--json", "worker/app/main.py", 1)]

    assert results(root, shell(command), facts=facts) == [expected]


def test_options_that_the_scan_does_not_know_are_not_correct(root):
    partial = [
        *FACTS,
        Fact("option", "--json", "worker/app/main.py", 1),
        Fact("option", None, "worker/app/main.py", 2, "not_detected"),
    ]

    assert results(root, shell("demo --nope")) == ["unverifiable"]
    assert results(root, shell("demo --nope"), facts=partial) == ["unverifiable"]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("npm run dev --workspace web", "error"),
        ("npm run storybook -w web", "ok"),
        ("npm run storybook --workspace=@shop/web", "ok"),
        ("pnpm --filter ./web storybook", "ok"),
        ("pnpm --filter @shop/web dev", "error"),
        ("yarn workspace @shop/web storybook", "ok"),
        ("yarn workspace @shop/api storybook", "error"),
        ("pnpm --filter 'web...' storybook", "unverifiable"),
    ],
)
def test_looks_for_the_script_in_the_package_that_is_named(root, command, expected):
    (root / "web/package.json").write_text(json.dumps({"name": "@shop/web"}))

    assert results(root, shell(command)) == [expected]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("docker compose up -d db", "ok"),
        ("docker compose up api nosuch", "error"),
        ("docker compose exec db psql -U demo", "ok"),
        ("docker compose logs --tail 100 db", "ok"),
        ("docker compose -f docker-compose.yml run --rm nosuch sh", "error"),
    ],
)
def test_checks_the_services_of_docker_compose(root, command, expected):
    (root / "docker-compose.yml").write_text(
        "name: shop\nservices:\n  # data\n  db:\n    image: x\n\n  api:\n    build: .\nvolumes:\n  data:\n"
    )

    assert results(root, shell(command)) == [expected]


def test_services_included_from_another_file_are_not_an_error(root):
    (root / "docker-compose.yml").write_text(
        "include:\n  - x.yml\nservices:\n  db:\n    image: x\n"
    )

    assert results(root, shell("docker compose up other")) == ["unverifiable"]


@pytest.mark.parametrize(
    "command",
    [
        "demo --token hunter2",
        "demo --api-key=hunter2",
        'curl -H "Authorization: Bearer hunter2" https://example.com',
        "curl -u admin:hunter2 https://example.com",
        "psql postgres://admin:hunter2@db/app",
        'docker run -e DB_PASSWORD="long hunter2" x',
        'demo "unclosed hunter2',
        "mysql -phunter2",
    ],
)
def test_never_shows_a_value_that_can_be_a_secret(root, command):
    found = run(root, shell(command))

    assert found
    assert all("hunter2" not in finding.message for finding in found)


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("uv run pytest tests/test_nope.py", "error"),
        ("python -m pytest -q tests/test_nope.py::test_x", "error"),
        ("pytest -x worker/app/main.py", "ok"),
        ("pytest -q -k slow --tb short worker", "ok"),
        ("pytest --unknown-option value", "ok"),
        ("pytest tests/<name>.py", "unverifiable"),
    ],
)
def test_a_test_file_that_does_not_exist_is_an_error(root, command, expected):
    assert results(root, shell(command)) == [expected]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("python -m worker.app --json", "ok"),
        ("python -m worker.app --nope", "error"),
        ("uv run python -m worker.app.main --nope", "error"),
        ("python -m http.server --nope", "ok"),
    ],
)
def test_an_unknown_option_of_a_module_is_an_error(root, command, expected):
    facts = [*FACTS, Fact("option", "--json", "worker/app/main.py", 1)]

    assert results(root, shell(command), facts=facts) == [expected]


@pytest.mark.parametrize(
    "text",
    [
        shell("python worker/app/main.py <<< input", "npm run nope"),
        shell("# see <<EOF", "npm run dev", "npm run nope"),
        shell("echo '<<EOF'", "npm run dev", "npm run nope"),
        shell("cat <<EOF", "npm run other", "EOF", "npm run dev", "npm run nope"),
        "\ufeff" + shell("npm run dev", "npm run nope"),
        "- a\n\n  ```bash\n  npm run dev\n\nSome text\n\n[a](nope.md)\n",
        "1. a\n   - b\n\n     ```bash\n     npm run dev\n   - c\n\n[a](nope.md)\n",
        "- ```bash\n  npm run dev\n  ```\n\n[a](nope.md)\n",
        "  ```bash\nnpm run dev\n  ```\n\n[a](nope.md)\n",
    ],
)
def test_nothing_hides_the_commands_that_follow(root, text):
    found = results(root, text)

    assert found[0] in ("ok", "unverifiable")
    assert [result for result in found if result != "unverifiable"] == ["ok", "error"]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("docker compose run --name job db", "ok"),
        ("docker compose run --name job nosuch sh", "error"),
        ("docker compose run --new-option db sh", "ok"),
        ("docker compose run --new-option x db sh", "unverifiable"),
        ("docker compose up --wait-timeout 60 db", "ok"),
        ("docker compose up --wait-timeout 60", "ok"),
        ("docker compose logs -f db", "ok"),
        ("docker compose logs -ft nosuch", "error"),
        ("docker compose exec -it db sh", "ok"),
        ("node -r dotenv/config server.js", "ok"),
        ("node -r dotenv/config nope.js", "error"),
        ("node --watch nope.js", "error"),
        ("node --new-option value server.js", "unverifiable"),
        ("bash -euo pipefail scripts/seed.sh", "ok"),
        ("bash -lc 'npm run x'", "unverifiable"),
        ("python -W ignore worker/app/main.py", "ok"),
        ("python -X dev nope.py", "error"),
    ],
)
def test_the_value_of_an_option_is_not_a_file_or_a_service(root, command, expected):
    (root / "server.js").write_text("")
    (root / "docker-compose.yml").write_text("services:\n  db:\n    image: x\n")

    assert results(root, shell(command)) == [expected]


def test_cd_with_a_dash_goes_back(root):
    commands = shell(
        "cd web && npm run storybook",
        "cd -",
        "npm run dev",
        "cd - && npm run storybook",
    )

    assert results(root, commands) == ["ok", "ok", "ok", "ok"]
    assert results(root, shell("cd -")) == []


@pytest.mark.parametrize(
    "text",
    [
        "[a](https://ana:hunter2@example.com/a)\n",
        "[a](https://example.com/a?x=1&access_token=hunter2)\n",
        "[a](//hunter2@example.com/a)\n",
        "[a](docs/nope.md?token=hunter2)\n",
        "[a](https://" + "x" * 75 + ":hunter2@example.com/a)\n",
        shell("curl https://example.com/a?api_key=hunter2"),
        shell("cat https://example.com/a?token=hunter2"),
    ],
)
def test_never_shows_the_credentials_of_a_link(root, text):
    found = run(root, text)

    assert found
    assert all("hunter2" not in finding.message for finding in found)


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("docker compose kill -s SIGINT db", "ok"),
        ("docker compose kill -s SIGINT nosuch", "error"),
        ("docker compose rm -sf db", "ok"),
        ("docker compose rm -s nosuch", "error"),
        ("bash -s -- stable", "unverifiable"),
        ("bash -s stable", "unverifiable"),
        ("tsx watch worker/app/main.py", "ok"),
        ("tsx watch src/nope.ts", "error"),
    ],
)
def test_the_same_letter_means_other_things_in_other_commands(root, command, expected):
    (root / "docker-compose.yml").write_text("services:\n  db:\n    image: x\n")

    assert results(root, shell(command)) == [expected]


@pytest.mark.parametrize(
    "command",
    [
        "bash -s -- --token hunter2",
        "node --token hunter2",
        "docker compose run --token hunter2 db",
        "docker compose exec --password hunter2 db",
        "python worker/app/main.py --token=hunter2",
    ],
)
def test_the_reason_does_not_show_a_value_either(root, command):
    found = run(root, shell(command))

    assert found
    assert all("hunter2" not in finding.message for finding in found)


@pytest.mark.parametrize(
    ("main", "expected"),
    [("import click\n", "unverifiable"), ("from tool.cli import main\n", "error")],
)
def test_the_options_of_a_nearby_script_are_not_those_of_the_package(
    root, main, expected
):
    (root / "tool/scripts").mkdir(parents=True)
    (root / "tool/__main__.py").write_text(main)
    (root / "tool/cli.py").write_text("")
    (root / "tool/scripts/seed.py").write_text("")
    other = "tool/scripts/seed.py" if expected == "unverifiable" else "tool/cli.py"
    facts = [*FACTS, Fact("option", "--json", other, 1)]

    assert results(root, shell("python -m tool --reload"), facts=facts) == [expected]


def test_options_of_a_library_that_the_scan_does_not_read_are_unverifiable(root):
    facts = [
        *FACTS,
        Fact("option", "--json", "worker/app/main.py", 1),
        Fact("dependency", "typer", "pyproject.toml", 2),
    ]

    assert results(root, shell("demo --reload"), facts=facts) == ["unverifiable"]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("pytest -ra tests/nope.py", "error"),
        ("uv run pytest -rA --cache-clear tests/nope.py", "error"),
        ("python -m pytest --strict-config tests/nope.py", "error"),
        ("pytest --doctest-modules -rs tests/nope.py", "error"),
        ("pytest --new-option tests/nope.py", "unverifiable"),
        ("pytest --new-option worker/app/main.py", "ok"),
        ("pytest --new-option tests/nope.py tests/other.py", "error"),
        ("pytest --ignore tests/nope.py worker", "ok"),
        ("docker compose up -y nosuch", "error"),
        ("docker compose up --attach-dependencies nosuch", "error"),
        ("docker compose up --new-option nosuch", "unverifiable"),
        ("docker compose up --new-option db", "ok"),
        ("docker compose up --new-option x nosuch", "error"),
        ("docker compose up -t 10 --scale db=2 db", "ok"),
        ("docker compose logs --since 10m nosuch", "error"),
        ("docker compose rm -v nosuch", "error"),
    ],
)
def test_an_unknown_option_never_makes_a_claim_correct(root, command, expected):
    (root / "docker-compose.yml").write_text("services:\n  db:\n    image: x\n")

    assert results(root, shell(command)) == [expected]


@pytest.mark.parametrize("mark", ["'END-OF'", "\\EOF", '"END.OF"', "-END-OF"])
def test_the_body_of_a_here_document_is_not_a_command(root, mark):
    end = mark.strip("'\"\\").removeprefix("-")
    commands = shell(f"cat > x.txt <<{mark}", "npm run other", end, "npm run nope")

    assert [result for result in results(root, commands) if result != "unverifiable"] == ["error"]
