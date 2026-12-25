import time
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


def test_an_alias_is_the_parameter_that_receives_the_environment(project):
    facts = project(
        **{
            "a.ts": "export function auth(jar: CookieJar, env: Env = process.env) {\n"
            "  return [jar.SIZE, env.AUTH_KEY];\n}\n",
            "b.ts": "export const read = (\n"
            "  jar: CookieJar,\n"
            "  env: Record<string, string | undefined> = process.env,\n"
            ") => env.FROM_RECORD;\n",
        }
    )

    assert found(facts, "env_var") == {("AUTH_KEY", "a.ts", 2), ("FROM_RECORD", "b.ts", 4)}


def test_leaves_out_what_vite_defines_however_it_is_read(project):
    facts = project(
        **{
            "a.ts": "const { DEV, VITE_A } = import.meta.env;\n",
            "b.ts": "const env = import.meta.env;\nexport const x = [env.MODE, env.VITE_B];\n",
            "c.ts": "export const mode = process.env.MODE;\n",
        }
    )

    assert found(facts, "env_var") == {
        ("VITE_A", "a.ts", 1),
        ("VITE_B", "b.ts", 2),
        ("MODE", "c.ts", 1),
    }


def test_does_not_take_a_piece_of_a_text_as_the_whole(project):
    facts = project(
        **{
            "app.js": 'const express = require("express");\n'
            "const app = express();\n"
            'app.get("/api" + version, handler);\n'
            'export const read = (n) => process.env["PREFIX_" + n];\n',
        }
    )

    assert found(facts, "route") == {(None, "app.js", 3)}
    assert found(facts, "env_var") == {(None, "app.js", 4)}


def test_does_not_drop_a_mount_path_that_comes_from_a_constant(project):
    facts = project(
        **{
            "app.js": 'import express from "express";\n'
            'import { API } from "./config";\n'
            'import users from "./users";\n'
            "const app = express();\n"
            "app.use(API, users);\n",
            "config.js": 'export const API = "/api";\n',
            "users.js": 'import { Router } from "express";\n'
            "const router = Router();\n"
            'router.get("/me", handler);\n'
            "export default router;\n",
        }
    )

    assert found(facts, "route") == {(None, "users.js", 3)}


def test_finds_the_routes_of_an_express_app_inside_a_class(project):
    facts = project(
        **{
            "server.ts": 'import express, { Router } from "express";\n'
            "class Server {\n"
            "  public app = express();\n"
            "  private router: Router = Router();\n"
            "  constructor() {\n"
            '    this.router.get("/items", list);\n'
            '    this.app.use("/api", this.router);\n'
            '    this.app.get("/health", health);\n'
            "  }\n"
            "}\n",
        }
    )

    assert found(facts, "route") == {
        ("GET /api/items", "server.ts", 6),
        ("GET /health", "server.ts", 8),
    }


def test_a_renamed_next_export_uses_its_public_name(project):
    facts = project(
        **{
            "package.json": '{"dependencies": {"next": "16"}}',
            "app/a/route.ts": "export const { handler: GET, POST: internal } = create();\n",
        }
    )

    assert found(facts, "route") == {("GET /a", "app/a/route.ts", 1)}


NEXT = '{"dependencies": {"next": "16"}}'


def express(project, body, **files):
    return project(**{"app.js": f'import express, {{ Router }} from "express";\n{body}', **files})


def values(facts, kind):
    return {fact.value for fact in facts if fact.kind == kind}


@pytest.mark.parametrize(
    "other",
    [
        "function b(env) { return env.INVENTED; }",
        "const b = (env) => env.INVENTED;",
        "const b = env => env.INVENTED;",
        "const b = ({ env }) => { return env.INVENTED; };",
        "function b(x: { a: string }, env: Other): { c: string } { return env.INVENTED; }",
        "class B { read(env: Other): Promise<{ a: string }> { return env.INVENTED; } }",
        "function b() { const env = other(); return env.INVENTED; }",
        "function b() { const { env } = other(); return env.INVENTED; }",
    ],
)
def test_a_name_means_the_environment_only_in_its_scope(project, other):
    text = f"function a(env = process.env) {{ return env.REAL; }}\n{other}\n"
    nested = f"const env = process.env;\n{other}\nexport const x = env.REAL;\n"

    # None: something was read there, and it is not known whether it is the environment.
    assert values(project(**{"a.ts": text}), "env_var") == {"REAL", None}
    assert values(project(**{"a.ts": nested}), "env_var") == {"REAL", None}


def test_a_name_that_changes_its_value_is_not_the_environment_for_sure(project):
    facts = project(**{"a.ts": "let env = process.env;\nenv = fake();\nenv.MAYBE;\n"})

    assert found(facts, "env_var") == {(None, "a.ts", 3)}


@pytest.mark.parametrize("prefix", ["getPrefix()", 'path.posix.join("/api", "v1")', "...args"])
def test_does_not_drop_a_mount_path_that_comes_from_a_call(project, prefix):
    facts = express(
        project,
        "const app = express();\nconst r = Router();\n"
        f'app.use({prefix}, r);\nr.get("/me", h);\n',
    )

    assert values(facts, "route") == {None}


def test_a_parameter_with_the_name_of_the_app_is_not_the_app(project):
    facts = express(
        project,
        'const app = express();\napp.get("/real", h);\n'
        'function t(app) { app.get("/not-express"); }\n'
        'const u = (app) => app.get("/neither");\n'
        'client.app.get("/nor-this");\n',
    )

    assert values(facts, "route") == {"GET /real"}


def test_mounts_only_what_the_other_file_exports_with_that_name(project):
    users = (
        'import { Router } from "express";\nconst r = Router();\nr.get("/me", h);\n'
        "export const logger = (req, res, next) => next();\n"
    )
    app = 'import { %s } from "./u";\nconst app = express();\napp.use("/x", %s);\n'

    logger = express(project, app % ("logger", "logger"), **{"u.js": users})
    renamed = express(
        project, app % ("users", "users"), **{"u.js": users + "export { r as users };\n"}
    )
    common = express(
        project, app % ("users", "users"), **{"u.js": users + "module.exports = { users: r };\n"}
    )

    assert values(logger, "route") == {None}
    assert values(renamed, "route") == {"GET /x/me"}
    assert values(common, "route") == {"GET /x/me"}


def test_a_file_without_a_default_export_is_not_a_page(project):
    facts = project(
        **{
            "package.json": NEXT,
            "app/x/page.tsx": "// export default function Page() {}\n",
            "pages/utils/format.ts": "export const f = 1;\n",
        }
    )

    assert found(facts, "route") == {
        (None, "app/x/page.tsx", 1),
        (None, "pages/utils/format.ts", 1),
    }


@pytest.mark.parametrize(
    ("config", "expected"),
    [
        ('module.exports = { basePath: "/docs" };', "GET /docs/a"),
        ('// basePath: "/old"\nexport default { reactStrictMode: true };', "GET /a"),
        ("module.exports = { basePath: process.env.BASE };", None),
        ('const basePath = "/docs";\nmodule.exports = { basePath };', None),
        ('module.exports = { pageExtensions: ["page.tsx"] };', None),
    ],
)
def test_applies_the_base_path_of_next(project, config, expected):
    facts = project(
        **{
            "package.json": NEXT,
            "next.config.js": config,
            "app/a/page.tsx": "export default 1;\n",
        }
    )

    assert values(facts, "route") == {expected}


def test_skips_installed_packages_and_names_the_contract_does_not_accept(tmp_path):
    for name in ("node_modules/x/index.js", "a\\b.js", "ok.js"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("process.env.PORT;\n")

    assert found(scan(tmp_path), "env_var") == {("PORT", "ok.js", 1)}


def test_a_bracket_inside_a_regular_expression_does_not_move_the_scopes(project):
    facts = project(
        **{"a.ts": "function a(env = process.env) { const r = /[({]/; return env.A; }\n"
           "function b(env) { return env.INVENTED; }\n"}
    )

    assert values(facts, "env_var") == {"A", None}


@pytest.mark.parametrize("piece", ["a:", "a:<", "import a ", "export { ", "=/[", "/*", "{a", "(a,"])
def test_a_long_line_does_not_block_the_scan(project, piece):
    start = time.perf_counter()

    facts = express(project, "const env = process.env; env.PORT;\n" + piece * 30_000)

    assert "PORT" in values(facts, "env_var")
    assert time.perf_counter() - start < 5
