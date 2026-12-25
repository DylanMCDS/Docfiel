"""Facts of a Python project, read without running or importing its code.

What the code computes at run time (a prefix from settings, the methods of a Django view) is
recorded as `not_detected`: a guess would reach the documentation as if it were true.
"""

import ast
import re
import tomllib
import warnings
from pathlib import PurePosixPath

from docfiel.model import Fact

FRAMEWORKS = ("fastapi", "flask", "django")
LOCK_FILES = {"uv.lock": "uv", "poetry.lock": "poetry", "pdm.lock": "pdm", "Pipfile.lock": "pipenv"}
# Manifests that say this is a Python project but that this version does not read.
UNREAD_MANIFESTS = ("setup.py", "setup.cfg", "Pipfile")

# Class -> whether it serves its routes without being included in another object.
ROUTERS = {
    "fastapi.FastAPI": True,
    "fastapi.applications.FastAPI": True,
    "fastapi.APIRouter": False,
    "fastapi.routing.APIRouter": False,
    "flask.Flask": True,
    "flask.Blueprint": False,
}
METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}
ROUTE_DECORATORS = METHODS | {"route", "api_route", "websocket"}
ROUTE_CALLS = {"add_api_route", "add_url_rule"}
INCLUDES = {"include_router", "register_blueprint", "mount"}

ENV_CALLS = {
    "os.getenv",
    "os.environ.get",
    "os.environ.pop",
    "os.environ.setdefault",
    "decouple.config",
}
# They read variables whose names cannot be told from the call itself.
ENV_UNREAD_CALLS = {"environ.Env", "environs.Env"}
SETTINGS_CLASSES = {"pydantic_settings.BaseSettings", "pydantic.BaseSettings"}

MAX_DEPTH = 30
MAX_PREFIXES = 50

# No two repeated spaces in a row in these patterns: a long line would take minutes.
_REQUIREMENT = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)(?:\s*\[[^\]]*\])?\s*(?=$|[<>=!~;@(])")
_REQUIREMENTS_FILE = re.compile(r"requirements([-_.].*)?\.txt")
_REQUIREMENTS_NAMES = {"base", "common", "main", "prod", "production", "staging", "local"}
_REQUIREMENTS_NAMES |= {"dev", "development", "test", "tests", "testing", "ci", "lint", "docs"}
_DEV_FILE = re.compile(r"dev|test|lint|docs|ci\.")
_TABLE = re.compile(r"\[\[?([\w.\-\"' ]+)\]\]?\s*(?:#.*)?")
_VERSION = re.compile(r"[0-9]+(\.[0-9]+)*")
_VERSION_RANGE = re.compile(r"[0-9A-Za-z.,<>=!~^*+| -]+")
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def detect(root, files):
    """Return the facts of every Python project among `files`, which are relative to `root`."""
    found = _Facts()
    sources = _read_all(root, files)
    projects = {}

    for file in sources:
        if _is_manifest(file):
            projects.setdefault(_project_dir(file), _Project()).manifests.append(file)

    modules = []
    for file, data in sources.items():
        if file.suffix != ".py":
            continue
        home = next((folder for folder in file.parents if folder in projects), None)
        if home is None:
            home = PurePosixPath(".")
            projects[home] = _Project()
        projects[home].code.append(file)
        try:
            module = _Module(file, _parse(data))
        except (SyntaxError, ValueError, RecursionError, MemoryError) as error:
            # Another Python version, or not Python at all: say so and go on.
            found.unknown("language", file, getattr(error, "lineno", None) or 1)
            continue
        projects[home].modules.append(module)
        modules.append(module)

    for file in filter(_is_unknown_requirements, sources):
        if any(folder in projects for folder in file.parents):
            found.unknown("dependency", file, 1)

    managed = _package_managers(found, sources)
    for folder, project in projects.items():
        _project_facts(found, sources, folder, project, managed)
    for module in modules:
        _env_vars(found, module)
        _options(found, module)
    _Routes(modules).collect(found)
    return found.sorted()


class _Facts:
    def __init__(self):
        self.items = []

    def add(self, kind, value, file, line):
        try:
            value.encode("utf-8")  # a string of the code may hold what no document can
        except UnicodeEncodeError:
            value = None
        if not value or not value.strip():
            self.unknown(kind, file, line)
        else:
            self.items.append(Fact(kind, value, str(file), line))

    def unknown(self, kind, file, line):
        self.items.append(Fact(kind, None, str(file), line, "not_detected"))

    def sorted(self):
        """The first appearance of each fact: the contract does not allow repeated ids."""
        unique = {}
        for fact in sorted(self.items, key=lambda f: (f.file, f.line, f.kind, f.value or "")):
            unique.setdefault(fact.id, fact)
        return list(unique.values())


class _Project:
    def __init__(self):
        self.manifests = []
        self.code = []
        self.modules = []


# --- Files


def _read_all(root, files):
    """Map each file this detector reads to its bytes, manifests of the root first."""
    base = root.resolve()
    sources = {}
    for file in sorted({PurePosixPath(file.as_posix()) for file in files}):
        if not (file.suffix == ".py" or _is_manifest(file) or _is_support(file)):
            continue
        if _is_test(file) or not _is_portable(str(file)):
            continue
        path = root / file
        try:
            if path.resolve().is_relative_to(base):
                sources[file] = path.read_bytes()
        except (OSError, RuntimeError):  # removed, unreadable, or a loop of links
            continue
    return sources


def _is_portable(name):
    """Whether the contract can hold this path."""
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return "\\" not in name and not re.match(r"[A-Za-z]:", name)


def _is_requirements(file):
    in_folder = file.parent.name == "requirements" and file.suffix == ".txt"
    return (in_folder and file.stem in _REQUIREMENTS_NAMES) or bool(_REQUIREMENTS_FILE.fullmatch(file.name))


def _is_unknown_requirements(file):
    """A text beside the requirements that may list more, or be a note: nobody can tell."""
    in_folder = file.parent.name == "requirements" and file.suffix == ".txt"
    return in_folder and "docs" not in file.parts and not _is_requirements(file)


def _is_manifest(file):
    return file.name in ("pyproject.toml", *UNREAD_MANIFESTS) or _is_requirements(file)


def _is_support(file):
    pins = file.name in LOCK_FILES or file.name == ".python-version"
    return pins or _is_unknown_requirements(file)


def _project_dir(file):
    return file.parent.parent if file.parent.name == "requirements" else file.parent


def _is_test(file):
    return (
        any(part in ("test", "tests") for part in file.parent.parts)
        or file.name == "conftest.py"
        or file.name.startswith("test_")
        or file.name.endswith("_test.py")
    )


def _parse(data):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ast.parse(data)


# --- Manifests


def _package_managers(found, sources):
    """Record the package managers and return the folders that have one."""
    folders = set()
    for file, data in sources.items():
        if file.name in LOCK_FILES:
            found.add("package_manager", LOCK_FILES[file.name], file, 1)
            folders.add(file.parent)
        elif file.name == "Pipfile":
            found.add("package_manager", "pipenv", file, 1)
            folders.add(file.parent)
        elif file.name == "pyproject.toml":
            toml = _Toml(data)
            for tool in ("uv", "poetry", "pdm"):
                if toml.table("tool", tool):
                    found.add("package_manager", tool, file, toml.header(f"tool.{tool}"))
                    folders.add(file.parent)
    by_folder = {}
    for file in filter(_is_requirements, sources):
        by_folder.setdefault(_project_dir(file), []).append(file)
    for folder, files in by_folder.items():
        found.add("package_manager", "pip", min(files, key=_main_first), 1)
        folders.add(folder)
    return folders


def _main_first(file):
    """`requirements.txt` before its variants, and those for development last."""
    return (file.name != "requirements.txt", bool(_DEV_FILE.search(file.name)), str(file))


def _project_facts(found, sources, folder, project, managed):
    pyproject = folder / "pyproject.toml"
    order = [pyproject, *sorted(filter(_is_requirements, project.manifests), key=_main_first)]
    order += [folder / name for name in UNREAD_MANIFESTS]
    order += project.code
    anchor = next(file for file in order if file in sources)
    found.add("language", "python", anchor, 1)

    runtime = []  # (name, file, line) of what the project needs to run
    has_metadata = False
    pinned = _python_version(found, sources, folder)
    if pyproject in sources:
        toml = _Toml(sources[pyproject])
        has_metadata = bool(toml.table("project") or toml.table("tool", "poetry"))
        runtime += _pyproject(found, pyproject, toml, pinned)
        if not any(parent in managed for parent in (folder, *folder.parents)):
            found.unknown("package_manager", pyproject, 1)
    for file in filter(_is_requirements, project.manifests):
        names = _requirements(found, file, sources[file])
        if not _DEV_FILE.search(file.name):
            runtime += names
    if not has_metadata:
        for name in UNREAD_MANIFESTS:
            if folder / name in sources:
                found.unknown("dependency", folder / name, 1)

    _frameworks(found, project, runtime, anchor)


def _python_version(found, sources, folder):
    """Record the version pinned for the project, in its folder or in one above."""
    for parent in (folder, *folder.parents):
        file = parent / ".python-version"
        if file not in sources:
            continue
        lines = sources[file].decode("utf-8", "replace").splitlines()
        for number, line in enumerate(lines, 1):
            version = line.strip()
            if _VERSION.fullmatch(version):
                exact = version if version.count(".") >= 2 else f"{version}.*"
                found.add("runtime", f"python=={exact}", file, number)
                return True
    return False


def _pyproject(found, file, toml, pinned):
    """Record what pyproject.toml declares and return its runtime dependencies."""
    if toml.error_line:
        found.unknown("dependency", file, toml.error_line)
        return []
    project, poetry = toml.table("project"), toml.table("tool", "poetry")
    runtime = []

    requires = project.get("requires-python")
    if isinstance(requires, str) and requires.strip():
        line = toml.key("project", "requires-python")
        _runtime(found, requires, file, line)
        pinned = True

    def requirements(table, items):
        names = []
        for item in items if isinstance(items, list) else []:
            if isinstance(item, str):  # a dictionary includes another group
                line = toml.literal(table, item)
                names.append((_requirement(found, item, file, line), file, line))
        return names

    runtime += requirements("project", project.get("dependencies"))
    for items in _table(project.get("optional-dependencies")).values():
        requirements("project.optional-dependencies", items)
    for items in toml.table("dependency-groups").values():
        requirements("dependency-groups", items)
    dynamic = project.get("dynamic")
    if isinstance(dynamic, list) and "dependencies" in dynamic:
        found.unknown("dependency", file, toml.key("project", "dynamic"))

    groups = {"tool.poetry.dependencies": poetry.get("dependencies")}
    groups["tool.poetry.dev-dependencies"] = poetry.get("dev-dependencies")
    for name, group in _table(poetry.get("group")).items():
        groups[f"tool.poetry.group.{name}.dependencies"] = _table(group).get("dependencies")
    for table, items in groups.items():
        for name, version in _table(items).items():
            line = toml.key(table, name)
            if name.lower() != "python":
                found.add("dependency", name, file, line)
                if table == "tool.poetry.dependencies":
                    runtime.append((name, file, line))
            elif isinstance(version, str):
                separator = "==" if version[:1].isdigit() else ""
                _runtime(found, separator + version, file, line)
                pinned = True

    if not pinned:
        found.unknown("runtime", file, 1)
    for table, scripts in (
        ("project.scripts", project.get("scripts")),
        ("project.gui-scripts", project.get("gui-scripts")),
        ("tool.poetry.scripts", poetry.get("scripts")),
    ):
        for name in _table(scripts):
            found.add("command", name, file, toml.key(table, name))
    return runtime


def _runtime(found, version, file, line):
    """Record the version of Python, unless the text is something else."""
    if _VERSION_RANGE.fullmatch(version) and re.search(r"[0-9*]", version):
        found.add("runtime", f"python{version}", file, line)
    else:
        found.unknown("runtime", file, line)


def _requirements(found, file, data):
    names = []
    for number, line in enumerate(data.decode("utf-8-sig", "replace").split("\n"), 1):
        text = re.split(r"(?:^|\s)#", line, maxsplit=1)[0].strip().rstrip("\\").strip()
        if text and not text.startswith("--") and not re.match(r"-[rcif]\b", text):
            names.append((_requirement(found, text, file, number), file, number))
    return names


def _requirement(found, text, file, line):
    """Record the name of a requirement. The rest may be a URL with credentials."""
    match = _REQUIREMENT.match(text)
    if match is None:
        found.unknown("dependency", file, line)
        return ""
    found.add("dependency", match[1], file, line)
    return match[1]


def _frameworks(found, project, runtime, anchor):
    recognized = False
    for name in (*FRAMEWORKS, "argparse"):
        places = [(file, line) for dependency, file, line in runtime if dependency.lower() == name]
        places += [
            (module.file, module.packages[name])
            for module in project.modules
            if name in module.packages
        ]
        if places:
            found.add("framework", name, *places[0])
            recognized = True
    if not recognized:
        found.unknown("framework", anchor, 1)


def _table(value):
    return value if isinstance(value, dict) else {}


class _Toml:
    """A parsed TOML document that can also tell the line of what it declares."""

    def __init__(self, data):
        self.error_line = None
        self.data = {}
        text = data.decode("utf-8-sig", "replace")
        try:
            data.decode("utf-8")
            self.data = tomllib.loads(text)
        except (ValueError, RecursionError) as error:
            match = re.search(r"at line (\d+)", str(error))
            self.error_line = int(match[1]) if match else 1
        self.lines = []  # (number, table, text)
        table = ""
        for number, line in enumerate(text.split("\n"), 1):
            header = _TABLE.fullmatch(line.strip())
            if header:
                table = re.sub(r"[\"' ]", "", header[1])
            elif not line.lstrip().startswith("#"):
                self.lines.append((number, table, line))
            if header:
                self.lines.append((number, table, ""))

    def table(self, *path):
        value = self.data
        for name in path:
            value = _table(value).get(name)
        return _table(value)

    def header(self, table):
        inside = (n for n, name, _ in self.lines if f"{name}.".startswith(f"{table}."))
        return next(inside, 1)

    def key(self, table, name):
        return self._line(table, rf"(?:^|[\s{{,.])[\"']?{re.escape(name)}[\"']?\s*=")

    def literal(self, table, value):
        return self._line(table, rf"[\"']{re.escape(value)}[\"']")

    def _line(self, table, pattern):
        """Look inside the table first; an inline table or a dotted key lives elsewhere."""
        search = re.compile(pattern).search
        inside = (n for n, name, text in self.lines if name == table and search(text))
        anywhere = (n for n, _, text in self.lines if search(text))
        return next(inside, None) or next(anywhere, None) or self.header(table)


# --- Code


class _Module:
    """The names a file imports and the text constants it defines."""

    def __init__(self, file, tree):
        self.file = file
        self.nodes = list(ast.walk(tree))
        self.path = file.with_suffix("").parts
        if self.path[-1] == "__init__":
            self.path = self.path[:-1]
        self.imports = {}  # local name -> (folder of a relative import or None, dotted parts)
        self.packages = {}  # top package -> line of its first import
        self.constants = {}
        self.bindings = _bindings(self.nodes)
        # Imported names that a parameter or an assignment also uses: which one applies depends
        # on the scope, so nothing is concluded from them. `name = None` is a failed import.
        self.shadowed = {name for name, places in self.bindings.items() if "other" in places}
        for node in self.nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parts = tuple(alias.name.split("."))
                    self._package(parts[0], node.lineno)
                    self.imports[alias.asname or parts[0]] = (
                        None,
                        parts if alias.asname else parts[:1],
                    )
            elif isinstance(node, ast.ImportFrom):
                self._import_from(node)
        # `from x import *` may give another value to any name assigned before it.
        stars = [node.lineno for node in self.nodes if _imports_all(node)]
        for node in tree.body:
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.lineno > max(stars, default=0):
                for name in _targets(node):
                    # Bound anywhere else: which value applies is only known at run time.
                    if len(self.bindings[name]) == 1:
                        self.constants[name] = self.text(node.value)

    def _package(self, name, line):
        self.packages[name] = min(line, self.packages.get(name, line))

    def _import_from(self, node):
        parts = tuple(node.module.split(".")) if node.module else ()
        folder = None
        if node.level:
            parents = self.file.parent.parts
            if node.level - 1 > len(parents):
                return
            folder = parents[: len(parents) - (node.level - 1)]
        else:
            self._package(parts[0], node.lineno)
        for alias in node.names:
            self.imports[alias.asname or alias.name] = (folder, (*parts, alias.name))

    def text(self, node):
        """The text of an expression when it can be told without running it, else None."""
        try:
            return self._text(node)
        except RecursionError:
            return None

    def _text(self, node):
        if isinstance(node, ast.Constant):
            return node.value if isinstance(node.value, str) else None
        if isinstance(node, ast.Name):
            return self.constants.get(node.id)
        if isinstance(node, ast.FormattedValue):
            plain = node.conversion == -1 and node.format_spec is None
            return self._text(node.value) if plain else None
        if isinstance(node, ast.JoinedStr):
            parts = [self._text(value) for value in node.values]
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            parts = [self._text(node.left), self._text(node.right)]
        else:
            return None
        return None if None in parts else "".join(parts)

    def dotted(self, node):
        """`environ.get` as `os.environ.get`, following absolute imports."""
        parts = _parts(node)
        if not parts or parts[0] not in self.imports:
            return ""
        folder, target = self.imports[parts[0]]
        return "" if folder is not None else ".".join((*target, *parts[1:]))


NAMED = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
NAMED += (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)


def _bindings(nodes):
    """Map each name to what gives it a value, in any scope: "import", "none" or "other"."""
    found = {}
    nothing = set()
    for node in nodes:
        is_constant = isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
        if is_constant and node.value.value is None:
            nothing.update(id(target) for target in node.targets)
    for node in nodes:
        names, kind = (), "other"
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            names, kind = (node.id,), "none" if id(node) in nothing else "other"
        elif isinstance(node, ast.arg):
            names = (node.arg,)
        elif isinstance(node, ast.alias):
            names, kind = (node.asname or node.name.split(".")[0],), "import"
        elif isinstance(node, NAMED):
            names = (node.name,)
        elif isinstance(node, ast.MatchMapping):
            names = (node.rest,)
        for name in names:
            found.setdefault(name, []).append(kind)
    return found


def _imports_all(node):
    return isinstance(node, ast.ImportFrom) and node.names[0].name == "*"


def _targets(node):
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return [target.id for target in targets if isinstance(target, ast.Name)]


def _parts(node):
    """The names in `a.b.c`, or () when it is another kind of expression."""
    names = []
    while isinstance(node, ast.Attribute):
        names.append(node.attr)
        node = node.value
    return (node.id, *reversed(names)) if isinstance(node, ast.Name) else ()


def _argument(call, position, name):
    if position is not None and len(call.args) > position:
        return call.args[position]
    return next((keyword.value for keyword in call.keywords if keyword.arg == name), None)


def _env_vars(found, module):
    def add(name, line):
        if name is not None and _ENV_NAME.fullmatch(name):
            found.add("env_var", name, module.file, line)
        else:
            found.unknown("env_var", module.file, line)

    def is_shadowed(node):
        parts = _parts(node)
        return bool(parts) and parts[0] in module.shadowed

    for name, line in _settings(module):
        add(name, line)
    for node in module.nodes:
        if isinstance(node, ast.Call):
            called = module.dotted(node.func)
            if called in ENV_CALLS:
                argument = _argument(node, 0, "key")
                add(None if is_shadowed(node.func) else module.text(argument), node.lineno)
            elif called in ENV_UNREAD_CALLS:
                add(None, node.lineno)
        elif isinstance(node, ast.Subscript):
            if isinstance(node.ctx, ast.Load) and module.dotted(node.value) == "os.environ":
                add(None if is_shadowed(node.value) else module.text(node.slice), node.lineno)
        elif isinstance(node, ast.Compare) and (
            isinstance(node.ops[0], (ast.In, ast.NotIn))
            and module.dotted(node.comparators[0]) == "os.environ"
        ):
            shadowed = is_shadowed(node.comparators[0])
            add(None if shadowed else module.text(node.left), node.lineno)


def _settings(module):
    """Yield the variable that fills each field of the pydantic settings classes, and its line."""
    classes = {node.name: node for node in module.nodes if isinstance(node, ast.ClassDef)}

    def options_of(node, depth=0):
        """The options of a class with those it inherits, or None if it is not a settings class."""
        if depth > MAX_DEPTH:
            return None
        inherited = {} if any(module.dotted(b) in SETTINGS_CLASSES for b in node.bases) else None
        for base in reversed(node.bases):
            parent = classes.get(base.id) if isinstance(base, ast.Name) else None
            options = options_of(parent, depth + 1) if parent not in (None, node) else None
            if options is not None:
                inherited = {**(inherited or {}), **options}
        return None if inherited is None else {**inherited, **_settings_options(module, node)}

    for node in classes.values():
        options = options_of(node)
        if options is None:
            continue
        prefix = module.text(options["env_prefix"]) if "env_prefix" in options else ""
        exact = False
        if "case_sensitive" in options:
            exact = getattr(options["case_sensitive"], "value", None)
        # `**options` may change any of them, and appears here with the name None.
        known = prefix is not None and isinstance(exact, bool) and None not in options
        for item in node.body:
            if not (isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)):
                continue
            field = item.target.id
            if field.startswith("_") or field == "model_config" or _is_class_var(item.annotation):
                continue
            alias = _alias(item)
            if alias is not None:
                yield module.text(alias), item.lineno
            elif known:
                name = prefix + field
                yield name if exact else name.upper(), item.lineno
            else:
                yield None, item.lineno


def _settings_options(module, node):
    options = {}
    for item in node.body:
        if isinstance(item, (ast.Assign, ast.AnnAssign)) and _targets(item) == ["model_config"]:
            if isinstance(item.value, ast.Call):
                options.update({keyword.arg: keyword.value for keyword in item.value.keywords})
            elif isinstance(item.value, ast.Dict):
                keys = [module.text(key) for key in item.value.keys]
                options.update(zip(keys, item.value.values, strict=True))
            else:
                options[None] = item.value
        elif isinstance(item, ast.ClassDef) and item.name == "Config":
            pairs = [part for part in item.body if isinstance(part, ast.Assign)]
            options.update({name: part.value for part in pairs for name in _targets(part)})
    options.update({keyword.arg: keyword.value for keyword in node.keywords})
    return options


def _is_class_var(annotation):
    kind = annotation.value if isinstance(annotation, ast.Subscript) else annotation
    return _parts(kind)[-1:] == ("ClassVar",)


def _alias(field):
    """The alias in `x: T = Field(alias=...)` or in `x: Annotated[T, Field(alias=...)]`."""
    calls = [field.value]
    if isinstance(field.annotation, ast.Subscript) and isinstance(field.annotation.slice, ast.Tuple):
        calls += field.annotation.slice.elts
    for call in calls:
        if isinstance(call, ast.Call):
            for name in ("validation_alias", "alias", "env"):
                alias = _argument(call, None, name)
                if alias is not None:
                    return alias
    return None


def _options(found, module):
    if "argparse" not in module.packages:
        return
    for node in module.nodes:
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "add_argument"
        ):
            continue
        for argument in node.args:
            name = module.text(argument)
            if name is None:
                found.unknown("option", module.file, node.lineno)
            elif name.startswith("-"):
                found.add("option", name, module.file, node.lineno)


class _Routes:
    """The routes of FastAPI and Flask with the prefixes of the objects that include them."""

    def __init__(self, modules):
        self.modules = modules
        self.by_name = {}
        for module in modules:
            if module.path:
                self.by_name.setdefault(module.path[-1], []).append(module)
        self.routers = {}  # (file, name) -> (serves on its own, prefix or None if unknown)
        self.included = {}  # (file, name) -> [(parent or None, prefix or None, replaces its own)]
        self.ambiguous = set()
        self.known = {}
        for module in modules:
            self._find_routers(module)
        for module in modules:
            self._find_includes(module)

    def collect(self, found):
        for module in self.modules:
            for node in module.nodes:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for decorator in node.decorator_list:
                        if _calls(decorator, ROUTE_DECORATORS):
                            self._route(found, module, decorator)
                elif _calls(node, ROUTE_CALLS):
                    self._route(found, module, node)
            self._django(found, module)

    def _find_routers(self, module):
        created = {}
        for node in module.nodes:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            if not isinstance(node.value, ast.Call):
                continue
            serves = ROUTERS.get(module.dotted(node.value.func))
            if serves is None:
                continue
            name = "url_prefix" if module.dotted(node.value.func).startswith("flask") else "prefix"
            prefix = self._prefix(module, node.value, name)
            for target in _targets(node):
                key = (module.file, target)
                if self.routers.get(key, (serves, prefix)) != (serves, prefix):
                    prefix = None  # two objects with one name
                self.routers[key] = (serves, prefix)
                created[target] = created.get(target, 0) + 1
        for name, count in created.items():
            if count != len(module.bindings[name]):
                self.ambiguous.add((module.file, name))  # also a parameter, or wrapped

    def _prefix(self, module, call, name):
        if any(keyword.arg is None for keyword in call.keywords):  # **options
            return None
        node = _argument(call, None, name)
        return "" if node is None else module.text(node)

    def _find_includes(self, module):
        for node in module.nodes:
            if not _calls(node, INCLUDES):
                continue
            kind = node.func.attr
            if kind == "mount":
                child, prefix = _argument(node, 1, "app"), module.text(_argument(node, 0, "path"))
            elif kind == "include_router":
                child, prefix = _argument(node, 0, "router"), self._prefix(module, node, "prefix")
            else:
                child = _argument(node, 0, "blueprint")
                prefix = self._prefix(module, node, "url_prefix")
            key = self._resolve(module, _parts(child))
            if key is not None:
                replaces = kind == "register_blueprint" and prefix != ""
                parent = self._resolve(module, _parts(node.func.value))
                self.included.setdefault(key, []).append((parent, prefix, replaces))

    def _resolve(self, module, parts, depth=0):
        """The router that `parts` names in this file, following imports between files."""
        if not parts or depth > MAX_DEPTH:
            return None
        if len(parts) == 1 and (module.file, parts[0]) in self.routers:
            return (module.file, parts[0])
        if parts[0] not in module.imports or parts[0] in module.shadowed:
            return None
        folder, target = module.imports[parts[0]]
        *path, name = (*target, *parts[1:])
        source = self._module(module, folder, tuple(path))
        return None if source is None else self._resolve(source, (name,), depth + 1)

    def _module(self, importer, folder, path):
        if folder is not None:
            full = (*folder, *path)
            candidates = self.by_name.get(full[-1], []) if full else []
            return next((module for module in candidates if module.path == full), None)
        if not path:
            return None
        # The import root is unknown (`src/`, a component): the closest file with that path wins.
        candidates = [m for m in self.by_name.get(path[-1], []) if m.path[-len(path) :] == path]
        closeness = [_common(module.path, importer.path) for module in candidates]
        if not candidates or closeness.count(max(closeness)) > 1:
            return None
        return candidates[closeness.index(max(closeness))]

    def _prefixes(self, key, depth=0):
        """Every prefix under which a router is served. None stands for one that is unknown."""
        if key in self.known:
            return self.known[key]
        if depth > MAX_DEPTH or key in self.ambiguous:
            return {None}
        self.known[key] = {None}  # a router that includes itself
        serves, own = self.routers[key]
        if key not in self.included:
            prefixes = {own if serves else None}
        else:
            prefixes = set()
            for parent, prefix, replaces in self.included[key]:
                inner = prefix if replaces else _join(prefix, own)
                outer = {None} if parent is None else self._prefixes(parent, depth + 1)
                prefixes |= {_join(start, inner) for start in outer}
            if len(prefixes) > MAX_PREFIXES:
                prefixes = {None}
        self.known[key] = prefixes
        return prefixes

    def _route(self, found, module, call):
        name = call.func.attr
        key = self._resolve(module, _parts(call.func.value))
        path = module.text(_argument(call, 0, "rule" if name in ("route", "add_url_rule") else "path"))
        if key is None:
            # Not a route unless it looks like one: `@cache.get("key")` is something else.
            web = "fastapi" in module.packages or "flask" in module.packages
            if web and path is not None and path.startswith("/"):
                found.unknown("route", module.file, call.lineno)
            return
        for method in self._methods(module, call, name):
            for prefix in self._prefixes(key):
                full = _join(prefix, path)
                if method is None or full is None:
                    found.unknown("route", module.file, call.lineno)
                else:
                    found.add("route", f"{method} {full or '/'}", module.file, call.lineno)

    def _methods(self, module, call, name):
        if name in METHODS or name == "websocket":
            return [name.upper()]
        node = _argument(call, None, "methods")
        if node is None:
            return ["GET"]
        if not isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return [None]
        methods = [module.text(item) for item in node.elts]
        return [method and method.upper() for method in methods]

    def _django(self, found, module):
        """Django routes do not say their method, and the contract needs it."""
        if "django" not in module.packages:
            return
        for node in module.nodes:
            if isinstance(node, ast.Call) and module.dotted(node.func) in (
                "django.urls.path",
                "django.urls.re_path",
            ):
                found.unknown("route", module.file, node.lineno)


def _calls(node, names):
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in names
    )


def _join(prefix, path):
    if prefix is None or path is None:
        return None
    return f"{prefix.rstrip('/')}/{path.lstrip('/')}" if path else prefix


def _common(one, other):
    count = 0
    for left, right in zip(one, other, strict=False):
        if left != right:
            break
        count += 1
    return count
