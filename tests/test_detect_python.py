import time
from pathlib import Path

import pytest
from docfiel.detectors.python import detect
from docfiel.model import Fact, dumps

FIXTURE = Path(__file__).parent / "fixtures" / "python"


def facts_of(root, kind=None):
    files = [path.relative_to(root) for path in root.rglob("*") if path.is_file()]
    facts = list(detect(root, files))
    dumps(Fact, facts)  # the contract also rejects repeated ids
    return [fact for fact in facts if kind in (None, fact.kind)]


def found(facts):
    return {(fact.value, fact.file, fact.line) for fact in facts}


@pytest.fixture
def project(tmp_path):
    """Write a project from {path: text} and return the facts of one kind as (value, file, line)."""

    def build(kind, files):
        for name, text in files.items():
            path = tmp_path / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return found(facts_of(tmp_path, kind))

    return build


def test_reads_dependencies_from_pyproject():
    facts = [f for f in facts_of(FIXTURE, "dependency") if f.file == "pyproject.toml"]
    assert found(facts) == {
        ("fastapi", "pyproject.toml", 7),
        ("uvicorn", "pyproject.toml", 8),
        ("reportlab", "pyproject.toml", 12),
        ("pytest", "pyproject.toml", 18),
        ("ruff", "pyproject.toml", 19),
    }


def test_reads_dependencies_from_requirements_without_copying_urls():
    facts = [f for f in facts_of(FIXTURE, "dependency") if f.file == "requirements.txt"]
    assert found(facts) == {
        ("fastapi", "requirements.txt", 3),
        ("httpx", "requirements.txt", 4),
        (None, "requirements.txt", 5),
    }


def test_reads_runtime_command_and_package_manager():
    assert found(facts_of(FIXTURE, "language")) == {("python", "pyproject.toml", 1)}
    assert found(facts_of(FIXTURE, "runtime")) == {("python>=3.11", "pyproject.toml", 4)}
    assert found(facts_of(FIXTURE, "command")) == {("shop", "pyproject.toml", 15)}
    assert found(facts_of(FIXTURE, "package_manager")) == {("pip", "requirements.txt", 1)}


def test_finds_fastapi_routes_with_their_line():
    assert found(facts_of(FIXTURE, "route")) == {
        ("GET /health", "shop/api.py", 14),
        ("GET /v1/orders", "shop/routers/orders.py", 6),
        ("DELETE /v1/orders/{order_id}", "shop/routers/orders.py", 11),
    }


def test_a_router_nobody_includes_has_no_known_route(project):
    code = "from fastapi import APIRouter\nr = APIRouter()\n@r.get('/x')\ndef x(): ...\n"
    assert project("route", {"api.py": code}) == {(None, "api.py", 3)}


def test_a_router_with_a_computed_prefix_has_no_known_route(project):
    code = (
        "from fastapi import APIRouter, FastAPI\napp = FastAPI()\nr = APIRouter()\n"
        "@r.get('/x')\ndef x(): ...\napp.include_router(r, prefix=settings.prefix)\n"
    )
    assert project("route", {"api.py": code}) == {(None, "api.py", 4)}


def test_finds_flask_routes_in_blueprints(project):
    files = {
        "app.py": (
            "from flask import Flask\nfrom views import bp\n\ndef create():\n"
            "    app = Flask(__name__)\n    app.register_blueprint(bp, url_prefix='/admin')\n"
            "    @app.route('/')\n    def home(): ...\n    return app\n"
        ),
        "views.py": (
            "from flask import Blueprint\nbp = Blueprint('v', __name__, url_prefix='/old')\n"
            "@bp.route('/users/<int:id>', methods=['GET', 'POST'])\ndef users(id): ...\n"
        ),
    }
    assert project("route", files) == {
        ("GET /", "app.py", 7),
        ("GET /admin/users/<int:id>", "views.py", 3),
        ("POST /admin/users/<int:id>", "views.py", 3),
    }


def test_recognizes_django_without_guessing_its_routes(project):
    files = {
        "requirements.txt": "Django==5.0\n",
        "site/urls.py": "from django.urls import path\n\nurlpatterns = [path('a/', view)]\n",
    }
    assert project("framework", files) == {("django", "requirements.txt", 1)}
    assert project("route", {}) == {(None, "site/urls.py", 3)}


def test_finds_argparse_and_its_options():
    frameworks = found(facts_of(FIXTURE, "framework"))
    assert frameworks == {("fastapi", "pyproject.toml", 7), ("argparse", "shop/cli.py", 1)}
    assert found(facts_of(FIXTURE, "option")) == {
        ("-v", "shop/cli.py", 7),
        ("--verbose", "shop/cli.py", 7),
    }


def test_finds_environment_variables():
    assert found(facts_of(FIXTURE, "env_var")) == {
        ("DATABASE_URL", "shop/api.py", 10),
        ("SHOP_DEBUG", "shop/api.py", 11),
    }


def test_finds_other_ways_to_read_a_variable(project):
    code = (
        "import os as system\nfrom os import environ, getenv as read\nNAME = 'CONSTANT'\n"
        "environ.get('ONE')\nread('TWO')\nsystem.environ[NAME]\n'FOUR' in environ\n"
        "environ['WRITTEN'] = 'x'\nread(name_from_elsewhere)\n"
    )
    assert project("env_var", {"a.py": code}) == {
        ("ONE", "a.py", 4),
        ("TWO", "a.py", 5),
        ("CONSTANT", "a.py", 6),
        ("FOUR", "a.py", 7),
        (None, "a.py", 9),
    }


def test_finds_the_variables_of_pydantic_settings(project):
    code = (
        "from typing import ClassVar\nfrom pydantic import AliasChoices, Field\n"
        "from pydantic_settings import BaseSettings, SettingsConfigDict\n\n"
        "class Settings(BaseSettings):\n"
        "    model_config = SettingsConfigDict(env_prefix='shop_')\n"
        "    database_url: str\n    token: str = Field('hunter2', alias='API_TOKEN')\n"
        "    limit: ClassVar[int] = 3\n"
        "    url: str = Field(validation_alias=AliasChoices('A', 'B'))\n"
    )
    assert project("env_var", {"settings.py": code}) == {
        ("SHOP_DATABASE_URL", "settings.py", 7),
        ("API_TOKEN", "settings.py", 8),
        (None, "settings.py", 10),
    }


def test_ignores_the_sample_projects_of_the_tests(project):
    manifest = "[project]\nname = 'x'\ndependencies = ['flask']\n"
    files = {"tests/sample/pyproject.toml": manifest, "tests/sample/uv.lock": ""}
    assert project(None, files) == set()


SETTINGS = "from pydantic_settings import BaseSettings, SettingsConfigDict\n"


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (
            "class S(BaseSettings):\n    model_config = {'case_sensitive': False}\n    key: str\n",
            {("KEY", "s.py", 4)},
        ),
        (
            "class S(BaseSettings):\n    model_config = {'case_sensitive': True}\n    key: str\n",
            {("key", "s.py", 4)},
        ),
        (
            "class S(BaseSettings):\n    model_config = {'case_sensitive': CASE}\n    key: str\n",
            {(None, "s.py", 4)},
        ),
        (
            "class S(BaseSettings):\n    key: Annotated[str, Field(validation_alias='API_KEY')]\n",
            {("API_KEY", "s.py", 3)},
        ),
        (
            ("class S(BaseSettings):\n"
            "    model_config: ClassVar[dict] = SettingsConfigDict(env_prefix='X_')\n    key: str\n"),
            {("X_KEY", "s.py", 4)},
        ),
        ("class S(BaseSettings, env_prefix='X_'):\n    key: str\n", {("X_KEY", "s.py", 3)}),
        (
            ("class Base(BaseSettings, env_prefix='X_'):\n    one: str\n\n"
            "class S(Base):\n    two: str\n"),
            {("X_ONE", "s.py", 3), ("X_TWO", "s.py", 6)},
        ),
    ],
)
def test_reads_how_a_settings_class_names_its_variables(project, code, expected):
    assert project("env_var", {"s.py": SETTINGS + code}) == expected


def test_an_empty_version_is_not_a_requirement(project):
    files = {"pyproject.toml": "[project]\nname = 'x'\nrequires-python = ''\n"}
    assert project("runtime", files) == {(None, "pyproject.toml", 1)}


def test_marks_an_unknown_framework_as_not_detected(project):
    files = {
        "pyproject.toml": "[project]\nname = 'x'\ndependencies = ['bottle']\n",
        "app.py": "import bottle\n",
    }
    assert project("framework", files) == {(None, "pyproject.toml", 1)}


def test_marks_what_a_pyproject_does_not_say_as_not_detected(project):
    files = {"pyproject.toml": "[project]\nname = 'x'\ndynamic = ['dependencies']\n"}
    assert project("dependency", files) == {(None, "pyproject.toml", 3)}
    assert project("runtime", {}) == {(None, "pyproject.toml", 1)}
    assert project("package_manager", {}) == {(None, "pyproject.toml", 1)}


def test_reads_a_poetry_project(project):
    text = (
        "[tool.poetry]\nname = 'x'\n\n[tool.poetry.dependencies]\npython = '^3.11'\n"
        "flask = '^3.0'\n\n[tool.poetry.group.dev.dependencies]\npytest = '*'\n"
    )
    files = {"pyproject.toml": text}
    expected = {("flask", "pyproject.toml", 6), ("pytest", "pyproject.toml", 9)}
    assert project("dependency", files) == expected
    assert project("runtime", {}) == {("python^3.11", "pyproject.toml", 5)}
    assert project("package_manager", {}) == {("poetry", "pyproject.toml", 1)}


def test_keeps_the_projects_of_a_monorepo_apart(project):
    files = {
        "api/pyproject.toml": "[project]\nname = 'a'\ndependencies = ['fastapi']\n",
        "job/pyproject.toml": "[project]\nname = 'b'\ndependencies = ['bottle']\n",
        "uv.lock": "version = 1\n",
    }
    assert project("framework", files) == {
        ("fastapi", "api/pyproject.toml", 3),
        (None, "job/pyproject.toml", 1),
    }
    assert project("package_manager", {}) == {("uv", "uv.lock", 1)}


def test_a_broken_file_does_not_stop_the_scan(project):
    files = {
        "pyproject.toml": "[project\n",
        "old.py": "x = 1\nprint 'python 2'\n",
        "good.py": "import os\nos.getenv('GOOD')\n",
    }
    assert project("env_var", files) == {("GOOD", "good.py", 2)}
    assert project("language", {}) == {("python", "pyproject.toml", 1), (None, "old.py", 2)}
    assert project("dependency", {}) == {(None, "pyproject.toml", 1)}


@pytest.mark.parametrize(
    "code",
    [
        "KEY = 'A'\ndef env(KEY):\n    return os.getenv(KEY)\n",
        "KEY = 'A'\nif os.name == 'nt':\n    KEY = 'B'\nos.getenv(KEY)\n",
        "KEY = 'A'\nKEY += '_B'\nos.getenv(KEY)\n",
        "KEY = 'A'\ntry:\n    from local import KEY\nexcept ImportError: ...\nos.getenv(KEY)\n",
        "KEY = 'A'\nfor KEY in names: ...\nos.getenv(KEY)\n",
        "from os import environ\ndef app(environ, start):\n    environ.get('PATH_INFO')\n",
    ],
)
def test_a_name_with_two_meanings_gives_no_variable(project, code):
    values = {value for value, _, _ in project("env_var", {"a.py": "import os\n" + code})}
    assert values == {None}


AMBIGUOUS_PREFIX = (
    "P = '/api'\nP += '/v1'\napp = FastAPI()\nr = APIRouter(prefix=P)\n"
    "app.include_router(r)\n@r.get('/x')\ndef x(): ...\n"
)
AMBIGUOUS_APP = "app = FastAPI()\ndef register(app):\n    @app.get('/x')\n    def x(): ...\n"


@pytest.mark.parametrize("code", [AMBIGUOUS_PREFIX, AMBIGUOUS_APP])
def test_a_name_with_two_meanings_gives_no_route(project, code):
    code = "from fastapi import APIRouter, FastAPI\n" + code
    assert {value for value, _, _ in project("route", {"a.py": code})} == {None}


def test_a_fallback_import_keeps_its_meaning(project):
    code = (
        "try:\n    from os import getenv\nexcept ImportError:\n    getenv = None\n"
        "def f():\n    from os import getenv\n    getenv('X')\n"
    )
    assert project("env_var", {"a.py": code}) == {("X", "a.py", 7)}


def test_only_known_names_in_a_requirements_folder_are_requirements(project):
    files = {"requirements/base.txt": "flask\n", "docs/requirements/notes.txt": "Overview\n"}
    assert project("dependency", files) == {("flask", "requirements/base.txt", 1)}


def test_a_version_that_is_not_a_version_is_not_copied(project):
    files = {"pyproject.toml": "[project]\nname = 'x'\nrequires-python = 'ask the team: now'\n"}
    assert project("runtime", files) == {(None, "pyproject.toml", 3)}


def test_a_manifest_that_is_not_utf8_is_not_read(tmp_path):
    (tmp_path / "pyproject.toml").write_bytes(b"[project]\nrequires-python = '>=3.\xff'\n")
    assert found(facts_of(tmp_path, "dependency")) == {(None, "pyproject.toml", 1)}
    assert found(facts_of(tmp_path, "runtime")) == set()


SPACES = " " * 20_000


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("pyproject.toml", f'[project]\ndescription = """\n[{SPACES}\n"""\n'),
        ("requirements.txt", f"flask{SPACES}?\n"),
    ],
    ids=["toml", "requirements"],
)
def test_long_runs_of_spaces_do_not_hang_the_scan(project, name, text):
    start = time.perf_counter()
    project("dependency", {name: text})
    assert time.perf_counter() - start < 1


def test_a_star_import_makes_constants_unknown(project):
    code = "import os\nKEY = 'A'\nfrom local_settings import *\nLATER = 'B'\n"
    code += "os.getenv(KEY)\nos.getenv(LATER)\n"
    assert project("env_var", {"a.py": code}) == {(None, "a.py", 5), ("B", "a.py", 6)}


def test_a_long_version_does_not_hang_the_scan(project):
    version = "1" * 20_000 + ":"
    text = f"[project]\nname = 'x'\nrequires-python = '{version}'\n"
    start = time.perf_counter()
    assert project("runtime", {"pyproject.toml": text}) == {(None, "pyproject.toml", 3)}
    assert time.perf_counter() - start < 1


def test_an_unknown_requirements_file_is_not_detected(project):
    files = {"requirements/base.txt": "flask\n", "requirements/api.txt": "fastapi\n"}
    assert project("dependency", files) == {
        ("flask", "requirements/base.txt", 1),
        (None, "requirements/api.txt", 1),
    }


def test_a_requirements_folder_without_python_says_nothing(project):
    assert project(None, {"requirements/login.txt": "The user signs in.\n"}) == set()


def test_says_nothing_about_a_repo_without_python(project):
    assert project(None, {"package.json": "{}", "requirements.md": "# Needs\n"}) == set()
