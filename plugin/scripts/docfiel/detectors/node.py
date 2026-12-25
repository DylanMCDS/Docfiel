"""Facts of a JavaScript or TypeScript project.

The sources are read with patterns, not with a full parser. What depends on run time
(a path built from a variable, a router nobody mounts) is `not_detected`, never a guess.

Paths of routes use one notation for every framework: `[id]` and `:id` become `{id}`,
and `[...slug]` becomes `{...slug}`. A handler that takes every method is `ANY`.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from docfiel.model import Fact

FRAMEWORKS = ("next", "vite", "react", "express")
DEPENDENCY_FIELDS = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")
LOCKFILES = {
    "package-lock.json": "npm",
    "npm-shrinkwrap.json": "npm",
    "pnpm-lock.yaml": "pnpm",
    "yarn.lock": "yarn",
    "bun.lock": "bun",
    "bun.lockb": "bun",
}
TYPESCRIPT = (".ts", ".tsx", ".mts", ".cts")
JAVASCRIPT = (".js", ".jsx", ".mjs", ".cjs")
COMPONENTS = (".vue", ".svelte", ".astro")  # read only for environment variables
HTTP_METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
# import.meta.env also carries values that Vite defines and nobody configures.
VITE_BUILT_IN = {"MODE", "BASE_URL", "PROD", "DEV", "SSR"}


def detect(root, files):
    root = root.resolve()
    paths = [PurePosixPath(file.as_posix()) for file in files]
    sources = {}
    for path in paths:
        if path.suffix in TYPESCRIPT + JAVASCRIPT + COMPONENTS and not _generated(path):
            text = _read(root, path)
            if text is not None:
                sources[path] = Source(path, text)
    packages = {}
    for path in paths:
        if path.name == "package.json":
            text = _read(root, path)
            if text is not None:
                packages[path.parent] = Package(path, text)

    facts = []
    for package in packages.values():
        facts += package.facts()
    facts += _languages(packages, sources)
    facts += _package_managers(packages, paths)
    for source in sources.values():
        facts += _env_vars(source)
    facts += _next_routes(packages, paths, sources)
    facts += _express_routes(sources)
    return _first_of_each(facts)


def _generated(path):
    return path.name.endswith((".d.ts", ".d.mts", ".d.cts", ".min.js"))


def _is_test(path):
    return "__tests__" in path.parts or bool(re.search(r"\.(test|spec)\.\w+$", path.name))


def _read(root, path):
    """The text of a file, or None when it is missing or is a link out of the repository."""
    try:
        full = (root / path).resolve()
        if not full.is_relative_to(root):
            return None
        return full.read_bytes().decode("utf-8-sig", errors="replace")
    except (OSError, RuntimeError):  # RuntimeError: a loop of links
        return None


def _first_of_each(facts):
    unique = {}
    for fact in sorted(facts, key=lambda fact: (fact.file, fact.line)):
        unique.setdefault(fact.id, fact)
    return list(unique.values())


def _missing(kind, path, line=1):
    return Fact(kind, None, str(path), line, "not_detected")


# package.json


class Package:
    def __init__(self, path, text):
        self.path = path
        try:
            data = json.loads(text)
        except (ValueError, RecursionError):
            data = None
        self.readable = isinstance(data, dict)
        self.data = data if self.readable else {}
        self.lines = _key_lines(text) if self.readable else {}

    def table(self, name):
        value = self.data.get(name)
        return value if isinstance(value, dict) else {}

    def uses(self, dependency):
        return any(dependency in self.table(name) for name in DEPENDENCY_FIELDS)

    def fact(self, kind, value, *keys):
        """A fact at the line of a key, or nothing when the value is not usable text."""
        if not isinstance(value, str) or not value.strip():
            return []
        value = value.encode("utf-8", errors="replace").decode("utf-8")
        return [Fact(kind, value, str(self.path), self.lines.get(keys, 1))]

    def facts(self):
        if not self.readable:
            return [_missing(kind, self.path) for kind in ("script", "dependency", "framework")]
        facts = []
        for name in self.table("scripts"):
            facts += self.fact("script", name, "scripts", name)
        frameworks = []
        for section in DEPENDENCY_FIELDS:
            for name in self.table(section):
                facts += self.fact("dependency", name, section, name)
                if name in FRAMEWORKS:
                    frameworks += self.fact("framework", name, section, name)
        facts += frameworks or [_missing("framework", self.path)]
        node = self.table("engines").get("node")
        if isinstance(node, str) and node.strip():
            separator = " " if node.strip()[0].isalnum() else ""
            facts += self.fact("runtime", f"node{separator}{node.strip()}", "engines", "node")
        return facts + self.commands() + self.package_manager()

    def commands(self):
        if isinstance(self.data.get("bin"), str):
            name = self.data.get("name")
            return self.fact("command", name.split("/")[-1], "bin") if isinstance(name, str) else []
        return [fact for name in self.table("bin") for fact in self.fact("command", name, "bin", name)]

    def package_manager(self):
        value = self.data.get("packageManager")
        if not isinstance(value, str):
            return []
        return self.fact("package_manager", value.split("@")[0], "packageManager")


def _key_lines(text):
    """Line of each key in the first two levels of a valid JSON object, by its path."""
    lines, stack, last, position = {}, [], None, 0
    for token in re.finditer(r'"(?:[^"\\]|\\.)*"|[{}\[\]:]', text):
        symbol = token.group()
        if symbol in "{[":
            stack.append(last)
            last = None
        elif symbol in "}]":
            stack.pop()
        elif symbol == ":":
            if len(stack) <= 2:
                lines[(*stack[1:], last)] = text.count("\n", 0, position) + 1
        else:
            last = json.loads(symbol)
            position = token.start()
    return lines


def _nearest(folders, path):
    """The closest folder of `folders` that contains `path`."""
    return next((parent for parent in path.parents if parent in folders), None)


def _languages(packages, sources):
    facts, known = [], set()
    for path in sources:
        owner = _nearest(packages, path)
        if path.suffix in COMPONENTS or ".config." in path.name:
            continue
        language = "typescript" if path.suffix in TYPESCRIPT else "javascript"
        if (owner, language) not in known:
            known.add((owner, language))
            facts.append(Fact("language", language, str(path), 1))
    owners = {owner for owner, _ in known}
    return facts + [_missing("language", p.path) for f, p in packages.items() if f not in owners]


def _package_managers(packages, paths):
    locks = {path.parent: path for path in paths if path.name in LOCKFILES}
    facts = [
        Fact("package_manager", LOCKFILES[path.name], str(path), 1)
        for path in paths
        if path.name in LOCKFILES
    ]
    # A workspace uses the package manager of the root.
    known = set(locks) | {folder for folder, p in packages.items() if p.package_manager()}
    facts += [
        _missing("package_manager", package.path)
        for package in packages.values()
        if _nearest(known, package.path) is None
    ]
    return facts


# Source files

_TOKENS = re.compile(
    r"""(?P<string>"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')"""
    r"""|(?P<template>`(?:[^`\\]|\\.)*`)"""
    r"""|(?P<comment>(?<!:)//[^\n]*|/\*.*?\*/)""",
    re.DOTALL,
)
_LITERAL = re.compile(r"""\s*(?:"([^"\\\n]*)"|'([^'\\\n]*)'|`([^`\\$]*)`)(?!\s*[+.])""")


def _blank(text):
    return re.sub(r"[^\n]", " ", text)


class Source:
    """A file in two versions of the same length, so a position is valid in both.

    `text` has no comments. `code` has no contents of strings either, except the
    expressions inside templates: a word found in `code` is code.
    """

    def __init__(self, path, raw):
        self.path = path
        self.text = _TOKENS.sub(lambda m: _blank(m[0]) if m["comment"] else m[0], raw)
        self.code = _TOKENS.sub(self._hide, raw)

    @staticmethod
    def _hide(match):
        token = match[0]
        if match["comment"]:
            return _blank(token)
        if match["string"]:
            return token[0] + _blank(token[1:-1]) + token[-1]
        inside = re.split(r"(\$\{[^}]*\})", token[1:-1])
        return "`" + "".join(p if i % 2 else _blank(p) for i, p in enumerate(inside)) + "`"

    def line(self, position):
        return self.text.count("\n", 0, position) + 1

    def literal(self, position):
        """The text that starts at `position`, or None if it is not a constant."""
        match = _LITERAL.match(self.text, position)
        return next(group for group in match.groups() if group is not None) if match else None

    def closing(self, position):
        """Position after the parenthesis that closes the one before `position`."""
        depth = 1
        for match in re.compile(r"[()]").finditer(self.code, position):
            depth += 1 if match[0] == "(" else -1
            if depth == 0:
                return match.end()
        return len(self.code)

    def fact(self, kind, value, position):
        confidence = "not_detected" if value is None else "detected"
        value = value and value.encode("utf-8", errors="replace").decode("utf-8")
        return Fact(kind, value, str(self.path), self.line(position), confidence)


_ENV_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_ENV_OBJECT = r"\b(?:process|import\.meta)\.env\b"
_ENV_READ = re.compile(
    rf"{_ENV_OBJECT}(?:\??\.({_ENV_NAME})(?![\w$])|(?:\?\.)?(\[))"
)
# "env = process.env", with or without a type, and "env: NodeJS.ProcessEnv".
_ENV_ALIAS = re.compile(
    rf"\b(\w+)\s*(?::(?:[^=;(){{}},<>\n]|<[^=;(){{}}<>]*>)+)?=\s*({_ENV_OBJECT})(?!\s*\??[.\[])"
    r"|\b(\w+)\s*\??:\s*NodeJS\.ProcessEnv\b"
)


def _env_vars(source):
    code = source.code
    facts = []

    def add(name, position, vite):
        if not vite or name not in VITE_BUILT_IN:
            valid = name is not None and re.fullmatch(_ENV_NAME, name)
            facts.append(source.fact("env_var", name if valid else None, position))

    for match in _ENV_READ.finditer(code):
        name = source.literal(match.end()) if match[2] else match[1]
        add(name, match.start(), match[0].startswith("import"))
    # Each name that holds the environment, and whether it is the one of Vite.
    aliases = {
        match[1] or match[3]: (match[2] or "").startswith("import")
        for match in _ENV_ALIAS.finditer(code)
    }
    owners = "|".join([_ENV_OBJECT, *(rf"\b{alias}\b" for alias in sorted(aliases))])
    for match in re.finditer(rf"\{{([^{{}}]*)\}}\s*=\s*({owners})(?!\s*\??[.\[])", code):
        vite = aliases.get(match[2], match[2].startswith("import"))
        for item in re.finditer(rf"(?:^|,)\s*({_ENV_NAME})", match[1]):
            add(item[1], match.start(1) + item.start(1), vite)
    for alias, vite in aliases.items():
        # Upper case only: the name may also belong to another object in the same file.
        for match in re.finditer(rf"(?<![\w$.]){alias}\??\.([A-Z_][A-Z0-9_]*)\b", code):
            add(match[1], match.start(), vite)
    return facts


# Next.js

_EXPORT_DEFAULT = re.compile(r"\bexport\s+default\b|\bexport\s*\{[^}]*\bdefault\b[^}]*\}")
_EXPORT_NAME = re.compile(r"\bexport\s+(?:async\s+)?(?:function\s*\*?|const|let|var)\s+(\w+)")
_EXPORT_LIST = re.compile(r"\bexport\s+(?:(?:const|let|var)\s+)?\{([^}]*)\}")


def _next_routes(packages, paths, sources):
    roots = {folder for folder, package in packages.items() if package.uses("next")}
    roots |= {path.parent for path in paths if re.fullmatch(r"next\.config\.\w+", path.name)}
    facts = []
    for path, source in sources.items():
        root = _nearest(roots, path)
        if root is None or path.suffix in COMPONENTS or _generated(path) or _is_test(path):
            continue
        parts = path.relative_to(root).parts
        parts = parts[1:] if parts[0] == "src" else parts
        if parts[0] == "app":
            facts += _app_route(source, parts[1:-1], path.stem)
        elif parts[0] == "pages":
            facts += _pages_route(source, parts[1:-1], path.stem)
    return facts


def _app_route(source, folders, stem):
    if stem not in ("page", "route"):
        return []
    # "_x" is private and "(.)x" shows another route in place: neither is a route.
    if any(folder.startswith(("_", "(.")) for folder in folders):
        return []
    # "(x)" groups files and "@x" is a slot: neither appears in the URL.
    route = _next_path([f for f in folders if not f.startswith(("(", "@"))])
    if stem == "page":
        return [source.fact("route", f"GET {route}", _default_export(source))]
    return [
        source.fact("route", f"{name} {route}", position)
        for name, position in _exports(source)
        if name in HTTP_METHODS
    ]


def _pages_route(source, folders, stem):
    if not folders and stem in ("_app", "_document", "_error", "404", "500"):
        return []
    route = _next_path([*folders, *([] if stem == "index" else [stem])])
    method = "ANY" if (*folders, stem)[0] == "api" else "GET"
    return [source.fact("route", f"{method} {route}", _default_export(source))]


def _next_path(segments):
    return "/" + "/".join(re.sub(r"\[{1,2}([^\[\]]+)\]{1,2}", r"{\1}", s) for s in segments)


def _default_export(source):
    match = _EXPORT_DEFAULT.search(source.code)
    return match.start() if match else 0


def _exports(source):
    for match in _EXPORT_NAME.finditer(source.code):
        yield match[1], match.start()
    for match in _EXPORT_LIST.finditer(source.code):
        for item in re.finditer(r"[^,]+", match[1]):
            # The public name comes last: "GET", "run as GET", "run: GET", "run: GET = fallback".
            name = item[0].split("=")[0].split(":")[-1].split()
            if name:
                yield name[-1], match.start(1) + item.start()


# Express

_IMPORTS_EXPRESS = re.compile(r"""(?:\bfrom\s*|\brequire\s*\(\s*)["']express["']""")
_CREATED = re.compile(
    r"\b(\w+)\s*(?::\s*[\w.]+\s*)?=\s*(?:express\s*\.\s*)?(express|Router)\s*\("
)
_PARAMETER = re.compile(r"[(,]\s*(\w+)\s*:\s*(?:express\.)?(Express|Application|Router)\b")
_IMPORT = re.compile(r"\bimport\s+(?!type\b)([^;'\"]+?)\s*from\s*(?=[\"'])")
_REQUIRE = re.compile(r"\b(?:const|let|var)\s+(\w+|\{[^}]*\})\s*=\s*require\s*\(\s*(?=[\"'])")
_MODULE_EXPORT = re.compile(r"(?:\bexport\s+default|\bmodule\s*\.\s*exports\s*=)\s*(\w+)")
_VERBS = "get|post|put|patch|delete|head|options|all"


@dataclass
class Module:
    """A file that uses Express: its routers, what it imports and where each one is mounted."""

    source: Source
    routers: dict  # name -> whether it is the application
    imports: dict  # local name -> (module, exported name)
    mounts: dict = field(default_factory=dict)  # name -> [(module, name of the parent, prefix)]


def _express_routes(sources):
    modules = {
        path: Module(source, _routers(source), _imports(source))
        for path, source in sources.items()
        if _IMPORTS_EXPRESS.search(source.text) and not _is_test(path)
    }
    for module in modules.values():
        _find_mounts(module, modules)
    facts = []
    for module in modules.values():
        for name, verb, route, position in _calls(module):
            for prefix in _prefixes(module, name, modules, ()):
                if route is None or prefix is None:
                    facts.append(module.source.fact("route", None, position))
                else:
                    value = f"{'ANY' if verb == 'all' else verb.upper()} {_join(prefix, route)}"
                    facts.append(module.source.fact("route", value, position))
    return facts


def _routers(source):
    routers = {m[1]: m[2] == "express" for m in _CREATED.finditer(source.code)}
    return routers | {m[1]: m[2] != "Router" for m in _PARAMETER.finditer(source.code)}


def _imports(source):
    """Local names bound to other files of the repository."""
    names = {}
    for match in [*_IMPORT.finditer(source.code), *_REQUIRE.finditer(source.code)]:
        target = source.literal(match.end())
        if target is None or not target.startswith("."):
            continue
        listed = re.search(r"\{([^}]*)\}", match[1])
        for item in listed[1].split(",") if listed else []:
            words = re.findall(r"\w+", item)
            if words:
                names[words[-1]] = (target, words[0])
        default = re.match(r"\w+", match[1])
        if default:
            names[default[0]] = (target, "default")
    return names


def _calls(module):
    """Each registered route as (router, verb, path or None, position)."""
    source = module.source
    for name in module.routers:
        for match in re.finditer(rf"\b{name}\s*\.\s*({_VERBS})\s*\(", source.code):
            route = source.literal(match.end())
            if route is None or route.startswith(("/", "*")):
                yield name, match[1], route, match.start()
        for match in re.finditer(rf"\b{name}\s*\.\s*route\s*\(", source.code):
            route = source.literal(match.end())
            position = source.closing(match.end())
            chained = re.compile(rf"\s*\.\s*({_VERBS})\s*\(")
            while verb := chained.match(source.code, position):
                yield name, verb[1], route, verb.start(1)
                position = source.closing(verb.end())


def _find_mounts(module, modules):
    source = module.source
    for parent in module.routers:
        for match in re.finditer(rf"\b{parent}\s*\.\s*use\s*\(", source.code):
            start, end = match.end(), source.closing(match.end()) - 1
            arguments = source.code[start:end]
            first = re.match(r"\s*(?:([\"'`])|(\w+)\s*(?:,|$))", arguments)
            prefix = source.literal(start)
            if prefix is None and first and first[2]:
                prefix = "" if _router_named(module, first[2], modules) else None
            elif prefix is None and re.match(r"\s*(?:require|\w+(?:\.\w+)*)\s*\(", arguments):
                prefix = ""  # a middleware or a router, not a path
            targets = [
                _router_named(module, word, modules) for word in re.findall(r"\w+", arguments)
            ]
            for call in re.finditer(r"\brequire\s*\(\s*", arguments):
                path = source.literal(start + call.end())
                if path:
                    targets.append(_exported(module, path, "default", modules))
            for target in targets:
                if target:
                    target[0].mounts.setdefault(target[1], []).append((module, parent, prefix))


def _router_named(module, name, modules):
    """The router that a name of this module stands for: (module, name), or None."""
    if name in module.routers:
        return module, name
    return _exported(module, *module.imports[name], modules) if name in module.imports else None


def _exported(module, target, name, modules):
    """The router that `module` gets when it imports `name` from `target`."""
    other = _resolve(module.source.path.parent, target, modules)
    if other is None:
        return None
    if name in other.routers:
        return other, name
    exported = _MODULE_EXPORT.search(other.source.code)
    if exported and exported[1] in other.routers:
        return other, exported[1]
    return (other, next(iter(other.routers))) if len(other.routers) == 1 else None


def _resolve(folder, target, modules):
    parts = list(folder.parts)
    for part in target.split("/"):
        if part == "..":
            if not parts:
                return None
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    base = PurePosixPath(*parts)
    # TypeScript imports "./users.js" to load "users.ts".
    stems = [base, base.with_suffix("")] if base.suffix in JAVASCRIPT else [base]
    for stem in stems:
        for ending in ("", *TYPESCRIPT, *JAVASCRIPT):
            for candidate in (PurePosixPath(f"{stem}{ending}"), stem / f"index{ending}"):
                if candidate in modules:
                    return modules[candidate]
    return None


def _prefixes(module, name, modules, seen):
    """Every path where a router answers; None stands for one that cannot be known."""
    key = (module.source.path, name)
    mounts = module.mounts.get(name, [])
    if key in seen or (not mounts and not module.routers[name]):
        return [None]
    if not mounts:
        return [""]
    return [
        None if above is None or prefix is None else _join(above, prefix) if prefix else above
        for parent, parent_name, prefix in mounts
        for above in _prefixes(parent, parent_name, modules, (*seen, key))
    ]


def _join(prefix, route):
    path = f"{prefix.rstrip('/')}/{route.strip('/')}".rstrip("/") or "/"
    return re.sub(r":(\w+)", r"{\1}", path)
