from pathlib import Path

import docfiel.detectors
import pytest
from docfiel.detectors.node import detect
from docfiel.model import Fact, dumps, loads
from docfiel.registry import discover

FIXTURES = Path(__file__).parent / "fixtures" / "node"


def scan(root):
    files = sorted(p.relative_to(root) for p in root.rglob("*") if p.is_file())
    return list(detect(root, files))


def found(facts, kind):
    """The facts of one kind as (value, file, line)."""
    return {(f.value, f.file, f.line) for f in facts if f.kind == kind}


@pytest.fixture
def project(tmp_path):
    """Write files in a temporary repository and return its facts."""

    def build(**files):
        for name, text in files.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return scan(tmp_path)

    return build


def test_reads_scripts_from_package_json():
    facts = scan(FIXTURES / "next-app")

    assert found(facts, "script") == {("dev", "package.json", 5), ("build", "package.json", 6)}
    assert found(facts, "dependency") == {
        ("next", "package.json", 10),
        ("react", "package.json", 11),
        ("typescript", "package.json", 14),
    }
    assert found(facts, "framework") == {("next", "package.json", 10), ("react", "package.json", 11)}
    assert found(facts, "runtime") == {("node>=20", "package.json", 8)}
    assert found(facts, "package_manager") == {("npm", "package-lock.json", 1)}
    assert {value for value, _, _ in found(facts, "language")} == {"typescript"}


def test_finds_next_routes_with_their_line():
    facts = scan(FIXTURES / "next-app")

    assert found(facts, "route") == {
        ("GET /", "app/page.tsx", 3),
        ("GET /products/{slug}", "app/(shop)/products/[slug]/page.tsx", 1),
        ("GET /api/items/{id}", "app/api/items/[id]/route.ts", 3),
        ("DELETE /api/items/{id}", "app/api/items/[id]/route.ts", 8),
    }


def test_finds_environment_variables():
    facts = scan(FIXTURES / "next-app")

    assert found(facts, "env_var") == {
        ("NEXT_PUBLIC_BASE_URL", "lib/config.ts", 2),
        ("API_TOKEN", "lib/config.ts", 3),
        ("DATABASE_URL", "lib/config.ts", 4),
        ("REDIS_URL", "lib/config.ts", 4),
    }


def test_handles_a_monorepo_with_two_packages():
    facts = scan(FIXTURES / "monorepo")

    assert found(facts, "script") == {
        ("dev", "package.json", 5),
        ("dev", "apps/web/package.json", 3),
        ("dev", "packages/api/package.json", 3),
    }
    assert found(facts, "framework") == {
        (None, "package.json", 1),
        ("react", "apps/web/package.json", 4),
        ("vite", "apps/web/package.json", 5),
        ("express", "packages/api/package.json", 4),
    }
    assert found(facts, "package_manager") == {("npm", "package-lock.json", 1)}
    assert found(facts, "route") == {("POST /orders", "packages/api/src/index.js", 4)}
    assert found(facts, "env_var") == {("VITE_API_URL", "apps/web/src/main.tsx", 1)}


def test_finds_express_routes_under_their_mount_path():
    facts = scan(FIXTURES / "express-api")

    assert found(facts, "route") == {
        ("GET /health", "src/server.js", 7),
        ("GET /api/users", "src/routes/users.js", 5),
        ("GET /api/users/{id}", "src/routes/users.js", 8),
        ("DELETE /api/users/{id}", "src/routes/users.js", 9),
    }
    assert found(facts, "command") == {("express-api", "package.json", 3)}
    assert found(facts, "package_manager") == {("pnpm", "package.json", 4)}


def test_does_not_guess_the_path_of_a_router_nobody_mounts(project):
    facts = project(
        **{
            "package.json": '{"dependencies": {"express": "5"}}',
            "users.js": 'import { Router } from "express";\n'
            "export const users = Router();\n"
            'users.get("/me", handler);\n',
        }
    )

    assert found(facts, "route") == {(None, "users.js", 3)}


def test_does_not_guess_a_route_or_a_variable_built_at_run_time(project):
    facts = project(
        **{
            "package.json": '{"dependencies": {"express": "5"}}',
            "app.js": 'import express from "express";\n'
            "const app = express();\n"
            "app.get(`${base}/items`, handler);\n"
            "export const read = (name) => process.env[name];\n",
        }
    )

    assert found(facts, "route") == {(None, "app.js", 3)}
    assert found(facts, "env_var") == {(None, "app.js", 4)}


def test_finds_reexported_next_handlers_and_pages_router(project):
    facts = project(
        **{
            "package.json": '{"dependencies": {"next": "16"}}',
            "src/app/auth/[...all]/route.ts": "export const { GET, POST } = handlers;\n",
            "src/app/hook/route.ts": "const run = 1;\nexport { run as PUT };\n",
            "src/app/_parts/page.tsx": "export default 1;\n",
            "pages/_app.tsx": "export default 1;\n",
            "pages/about.tsx": "\nexport default 1;\n",
            "pages/api/ping.ts": "export default 1;\n",
        }
    )

    assert found(facts, "route") == {
        ("GET /auth/{...all}", "src/app/auth/[...all]/route.ts", 1),
        ("POST /auth/{...all}", "src/app/auth/[...all]/route.ts", 1),
        ("PUT /hook", "src/app/hook/route.ts", 2),
        ("GET /about", "pages/about.tsx", 2),
        ("ANY /api/ping", "pages/api/ping.ts", 1),
    }


def test_marks_what_it_does_not_recognize_as_not_detected(project):
    facts = project(**{"package.json": '{\n  "dependencies": {"left-pad": "1"}\n}'})

    missing = {(f.kind, f.file, f.line) for f in facts if f.confidence == "not_detected"}
    assert missing == {
        ("framework", "package.json", 1),
        ("language", "package.json", 1),
        ("package_manager", "package.json", 1),
    }
    assert found(facts, "dependency") == {("left-pad", "package.json", 2)}


@pytest.mark.parametrize("text", ["{ not json", "[]", "[" * 100_000, ""])
def test_a_broken_package_json_is_not_detected_and_does_not_stop_the_scan(project, text):
    facts = project(**{"package.json": text, "a.js": "process.env.PORT;\n"})

    assert (None, "package.json", 1) in found(facts, "script")
    assert found(facts, "env_var") == {("PORT", "a.js", 1)}


def test_ignores_fields_with_an_unexpected_shape(project):
    facts = project(
        **{
            "package.json": '{"scripts": ["dev"], "dependencies": null, "bin": 3,'
            ' "engines": "node", "packageManager": {}, "devDependencies": {"": "1", "\\ud800": "1"}}'
        }
    )

    assert loads(Fact, dumps(Fact, facts)) == facts
    assert [fact.hash for fact in facts]
    assert found(facts, "script") == set()


def test_does_not_read_a_link_that_leaves_the_repository(tmp_path):
    (tmp_path / "outside.js").write_text("process.env.OUTSIDE;\n")
    root = tmp_path / "repo"
    root.mkdir()
    (root / "linked.js").symlink_to(tmp_path / "outside.js")

    assert found(detect(root, [Path("linked.js")]), "env_var") == set()
    assert found(detect(tmp_path, [Path("outside.js")]), "env_var") == {
        ("OUTSIDE", "outside.js", 1)
    }


def test_a_repository_without_javascript_has_no_facts(project):
    assert project(**{"main.py": "import os\n"}) == []
    assert project(**{"package.json": "{}"}) != []


@pytest.mark.parametrize("name", ["next-app", "express-api", "monorepo"])
def test_the_facts_follow_the_contract(name):
    facts = scan(FIXTURES / name)

    assert facts
    assert loads(Fact, dumps(Fact, facts)) == facts


def test_the_registry_finds_the_detector():
    names = [module.__name__ for module in discover(docfiel.detectors)]

    assert "docfiel.detectors.node" in names
    assert detect(FIXTURES / "next-app", [Path("package.json")])


def test_finds_variables_read_through_another_name(project):
    facts = project(
        **{
            "a.ts": "export function read(env = process.env) {\n  return env.FROM_DEFAULT;\n}\n",
            "b.ts": "type Env = Record<string, string | undefined>;\n"
            "export const read = (vars: Env = process.env) => vars.FROM_TYPED?.trim();\n",
            "c.ts": "export const read = (env: NodeJS.ProcessEnv) => env.FROM_PARAMETER;\n",
            "d.ts": "export const read = (env) => env.UNRELATED;\n",
            "e.ts": "const env = process.env;\nenv.toString();\nconst { UNPACKED } = env;\n",
        }
    )

    assert found(facts, "env_var") == {
        ("FROM_DEFAULT", "a.ts", 2),
        ("FROM_TYPED", "b.ts", 2),
        ("FROM_PARAMETER", "c.ts", 1),
        ("UNPACKED", "e.ts", 3),
    }
