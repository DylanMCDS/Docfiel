"""Facts of a JavaScript or TypeScript project.

The sources are read with patterns, not with a full parser. What depends on run time
(a path built from a variable, a router nobody mounts) is `not_detected`, never a guess.

Paths of routes use one notation for every framework: `[id]` and `:id` become `{id}`,
and `[...slug]` becomes `{...slug}`. A handler that takes every method is `ANY`.
"""

import json
import re
from bisect import bisect_right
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
    paths = [path for file in files if _usable(path := PurePosixPath(file.as_posix()))]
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


def _usable(path):
    """Leave out installed packages and the names that the contract does not accept."""
    return "node_modules" not in path.parts and not re.search(r"\\|^[A-Za-z]:", str(path))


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
    r"""|(?P<comment>(?<!:)//[^\n]*|/\*.*?(?:\*/|\Z))"""
    r"""|(?P<regex>(?<=[=(,:\[!&|?{};])\s*/(?![/*])(?:[^/\\\n\[]|\\.|\[(?:[^\]\\\n]|\\.){0,200}\]){1,500}/)""",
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
        self._bindings = {}
        self._read_brackets()

    @staticmethod
    def _hide(match):
        token = match[0]
        if match["comment"] or match["regex"]:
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

    # Scopes. A name belongs to its closest declaration, so two functions can use the same one.

    def _read_brackets(self):
        self.close, self.parent = {}, {}  # by the position of the opening bracket
        self._changes, self._owners = [], []  # which bracket is open from each position on
        stack = []
        for match in re.finditer(r"[(){}\[\]]", self.code):
            if match[0] in "([{":
                self.parent[match.start()] = stack[-1] if stack else None
                stack.append(match.start())
            elif stack:
                self.close[stack.pop()] = match.start()
            self._changes.append(match.end())
            self._owners.append(stack[-1] if stack else None)

    def enclosing(self, position):
        """Position of the closest bracket that is open at `position`, or None."""
        index = bisect_right(self._changes, position) - 1
        return self._owners[index] if index >= 0 else None

    def after(self, bracket):
        return self.close.get(bracket, len(self.code)) + 1

    def _before(self, position):
        return self.code[max(0, position - 200) : position].rstrip()

    def _block(self, position):
        """The block that contains `position`, as (start, end)."""
        bracket = self.enclosing(position)
        while bracket is not None and self.code[bracket] != "{":
            bracket = self.parent[bracket]
        return (0, len(self.code)) if bracket is None else (bracket, self.after(bracket))

    def _body_end(self, position):
        """Where the function whose parameters end at `position` ends, or None if it is not one."""
        code, end = self.code, len(self.code)
        typed = re.compile(r"\s*:").match(code, position) is not None
        while position < end:
            char = code[position]
            if code.startswith("=>", position):
                position += 2
                body = re.compile(r"\s*\{").match(code, position)
                return self.after(body.end() - 1) if body else self._expression_end(position)
            if char == "{" and not (typed and self._before(position)[-1:] in ":|&<,"):
                return self.after(position)
            if char in "([{":
                if not typed:
                    return None
                position = self.after(position)
            elif char.isspace() or (typed and char not in ";)]}"):
                position += 1
            else:
                return None
        return None

    def _expression_end(self, position):
        while position < len(self.code) and self.code[position] not in ";,)]}":
            opens = self.code[position] in "([{"
            position = self.after(position) if opens else position + 1
        return position

    def bindings(self, name):
        """Each declaration of `name` as (start, end, position); it holds from start to end."""
        if name not in self._bindings:
            found = []
            for match in re.finditer(rf"(?<![\w$]){re.escape(name)}(?![\w$])", self.code):
                scope = self._scope(match.start(), match.end())
                if scope:
                    found.append((*scope, match.start()))
            self._bindings[name] = found
        return self._bindings[name]

    def _scope(self, start, end):
        """Where the name at `start` holds, or None when it is a use and not a declaration."""
        before = self._before(start)
        if before.endswith("..."):
            before = before[:-3].rstrip()
        elif before.endswith("."):
            return None
        if re.search(r"\b(?:const|let|var|function|class)$", before):
            return self._block(start)
        if re.compile(r"\s*=>").match(self.code, end) and not before.endswith(":"):
            return start, self._body_end(end)
        if not re.search(r"[(,{\[:]$|\b(?:private|public|protected|readonly)$", before):
            return None
        bracket = self.enclosing(start)
        if before.endswith(":") and (bracket is None or self.code[bracket] != "{"):
            return None  # a type
        while bracket is not None and self.code[bracket] != "(":  # a pattern: { a: [name] }
            before = self._before(bracket)
            if re.search(r"\b(?:const|let|var)$", before):
                return self._block(bracket)
            if not re.search(r"[(,{\[:]$", before):
                return None
            bracket = self.parent[bracket]
        if bracket is None or re.search(r"\b(?:if|for|while|switch|with)$", self._before(bracket)):
            return None
        body = self._body_end(self.after(bracket))
        return (bracket, body) if body else None

    def owner(self, name, position):
        """Position of the declaration that `name` refers to at `position`, or None."""
        scopes = [b for b in self.bindings(name) if b[0] <= position < b[1]]
        return min(scopes, key=lambda b: b[1] - b[0])[2] if scopes else None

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
    rf"\b(\w+)\s*(?::(?:[^=;(){{}},<>\n]|<[^=;(){{}}<>]{{0,200}}>){{1,200}})?=\s*({_ENV_OBJECT})(?!\s*\??[.\[])"
    r"|\b(\w+)\s*\??:\s*NodeJS\.ProcessEnv\b"
)

_ENV_UNPACK = re.compile(
    rf"\{{([^{{}}]*)\}}\s*=\s*({_ENV_OBJECT}|(?<![\w$.])\w+)(?!\s*\??[.\[(\w])"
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
    # Each declaration that holds the environment, and whether it is the one of Vite.
    aliases = {}
    for match in _ENV_ALIAS.finditer(code):
        name, position = (match[1], match.start(1)) if match[1] else (match[3], match.start(3))
        if source.owner(name, position) == position:
            aliases[name, position] = (match[2] or "").startswith("import")
    for match in _ENV_UNPACK.finditer(code):
        key = (match[2], source.owner(match[2], match.start(2)))
        if key in aliases or re.match(_ENV_OBJECT, match[2]):
            vite = aliases.get(key, match[2].startswith("import"))
            for item in re.finditer(rf"(?:^|,)\s*({_ENV_NAME})", match[1]):
                add(item[1], match.start(1) + item.start(1), vite)
    for name in sorted({name for name, _ in aliases}):
        # With another value assigned later, what the name holds is not known.
        changed = {
            source.owner(name, match.start())
            for match in re.finditer(rf"(?<![\w$.]){name}\s*=(?![=>])", code)
            if source.owner(name, match.start()) != match.start()
        }
        # Upper case only: an environment object also has methods.
        for match in re.finditer(rf"(?<![\w$.]){name}\??\.([A-Z_][A-Z0-9_]*)\b", code):
            owner = source.owner(name, match.start())
            # Inside a function that receives it, the same name may hold something else.
            sure = (name, owner) in aliases and owner not in changed
            add(match[1] if sure else None, match.start(), aliases.get((name, owner), False))
    return facts


# Next.js

_EXPORT_DEFAULT = re.compile(r"\bexport\s+default\b|\bexport\s*\{[^{}]*\bdefault\b[^{}]*\}")
_EXPORT_NAME = re.compile(r"\bexport\s+(?:async\s+)?(?:function\s*\*?|const|let|var)\s+(\w+)")
_EXPORT_LIST = re.compile(r"\bexport\s+(?:(?:const|let|var)\s+)?\{([^{}]*)\}")


def _next_routes(packages, paths, sources):
    roots = {folder for folder, package in packages.items() if package.uses("next")}
    roots |= {path.parent for path in paths if re.fullmatch(r"next\.config\.\w+", path.name)}
    bases = {root: _base_path(root, sources) for root in roots}
    facts = []
    for path, source in sources.items():
        root = _nearest(roots, path)
        if root is None or path.suffix in COMPONENTS or _generated(path) or _is_test(path):
            continue
        parts = path.relative_to(root).parts
        parts = parts[1:] if parts[0] == "src" else parts
        if parts[0] == "app":
            facts += _app_route(source, parts[1:-1], path.stem, bases[root])
        elif parts[0] == "pages":
            facts += _pages_route(source, parts[1:-1], path.stem, bases[root])
    return facts


def _base_path(root, sources):
    """The prefix of every route in the configuration of Next.js, or None if it is not known."""
    for path, source in sources.items():
        if path.parent == root and path.name.startswith("next.config."):
            if re.search(r"\bpageExtensions\b", source.code):
                return None  # other files are the pages
            uses = list(re.finditer(r"\bbasePath\b", source.code))
            if uses:
                value = re.compile(r"\s*:").match(source.code, uses[0].end())
                return source.literal(value.end()) if value and len(uses) == 1 else None
    return ""


def _app_route(source, folders, stem, base):
    if stem not in ("page", "route"):
        return []
    # "_x" is private and "(.)x" shows another route in place: neither is a route.
    if any(folder.startswith(("_", "(.")) for folder in folders):
        return []
    # "(x)" groups files and "@x" is a slot: neither appears in the URL.
    route = _next_path([f for f in folders if not f.startswith(("(", "@"))])
    if stem == "page":
        return [_page(source, "GET", route, base)]
    return [
        _next_route(source, name, route, base, position)
        for name, position in _exports(source)
        if name in HTTP_METHODS
    ]


def _pages_route(source, folders, stem, base):
    if not folders and stem in ("_app", "_document", "_error", "404", "500"):
        return []
    route = _next_path([*folders, *([] if stem == "index" else [stem])])
    method = "ANY" if (*folders, stem)[0] == "api" else "GET"
    return [_page(source, method, route, base)]


def _page(source, method, route, base):
    """Next.js serves the default export; without one, the file is not a page."""
    match = _EXPORT_DEFAULT.search(source.code) or _MODULE_EXPORT.search(source.code)
    if match is None:
        return source.fact("route", None, 0)
    return _next_route(source, method, route, base, match.start())


def _next_route(source, method, route, base, position):
    value = None if base is None else f"{method} {_join(base, route)}"
    return source.fact("route", value, position)


def _next_path(segments):
    return "/" + "/".join(re.sub(r"\[{1,2}([^\[\]]+)\]{1,2}", r"{\1}", s) for s in segments)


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
_PARAMETER = re.compile(r"\b(\w+)\s*:\s*(?:express\.)?(Express|Application|Router)\b")
_IMPORT = re.compile(r"\bimport\s+(?!type\b)((?:(?!\bimport\b)[^;'\"]){1,2000}?)\s*from\s*(?=[\"'])")
_REQUIRE = re.compile(r"\b(?:const|let|var)\s+(\w+|\{[^{}]*\})\s*=\s*require\s*\(\s*(?=[\"'])")
_MODULE_EXPORT = re.compile(r"\bexport\s+default\b\s*(\w*)|\bmodule\s*\.\s*exports\s*=\s*(\w*)")
_COMMON_LIST = re.compile(r"\bmodule\s*\.\s*exports\s*=\s*\{([^{}]*)\}")
_COMMON_NAME = re.compile(r"(?<![\w$])(?:module\s*\.\s*)?exports\s*\.\s*(\w+)\s*=\s*(\w+)\s*(?:;|\n|$)")
_VERBS = "get|post|put|patch|delete|head|options|all"
_CALL = re.compile(rf"(?<![\w$.])(this\s*\.\s*)?(\w+)\s*\.\s*({_VERBS}|route|use)\s*\(")
_CHAINED = re.compile(rf"\s*\.\s*({_VERBS})\s*\(")


@dataclass
class Module:
    """A file that uses Express. A router is known by its name and the place of its declaration."""

    source: Source
    routers: dict  # router -> whether it is an application
    imports: dict  # local name -> (file, exported name)
    exports: dict  # exported name -> router
    mounts: dict = field(default_factory=dict)  # router -> [(module, parent, prefix)]


def _express_routes(sources):
    modules = {}
    for path, source in sources.items():
        if _IMPORTS_EXPRESS.search(source.text) and not _is_test(path):
            routers = _routers(source)
            modules[path] = Module(source, routers, _imports(source), _exported(source, routers))
    for module in modules.values():
        _find_mounts(module, modules)
    facts = []
    for module in modules.values():
        for router, verb, route, position in _calls(module):
            for prefix in _prefixes(module, router, modules, ()):
                known = route is not None and prefix is not None
                method = "ANY" if verb == "all" else verb.upper()
                value = f"{method} {_join(prefix, route)}" if known else None
                facts.append(module.source.fact("route", value, position))
    return facts


def _reference(source, name, position, of_this):
    """What identifies the variable `name`, or the property `this.name`, at `position`."""
    return ("this", name) if of_this else (name, source.owner(name, position))


def _routers(source):
    routers = {}
    for match in _CREATED.finditer(source.code):
        router = _reference(source, match[1], match.start(), False)
        if router[1] is None or source.code.endswith("this.", 0, match.start()):
            router = ("this", match[1])  # a property of a class
        routers[router] = match[2] == "express"
    for match in _PARAMETER.finditer(source.code):
        router = _reference(source, match[1], match.start(), False)
        if router[1] == match.start():
            routers.setdefault(router, match[2] != "Router")
    return routers


def _exported(source, routers):
    """The routers that other files can import, by the name they are exported with."""
    names = {}
    for match in _EXPORT_NAME.finditer(source.code):
        names[match[1]] = match[1]
    for match in _MODULE_EXPORT.finditer(source.code):
        names["default"] = match[1] or match[2] or ""
    for pattern, separator in ((_EXPORT_LIST, r"\bas\b"), (_COMMON_LIST, ":")):
        for match in pattern.finditer(source.code):
            for item in match[1].split(","):
                words = [word.strip() for word in re.split(separator, item)]
                if separator == ":":
                    words.reverse()
                names[words[-1]] = words[0]
    for match in _COMMON_NAME.finditer(source.code):
        names[match[1]] = match[2]
    end = len(source.code)
    found = {public: (local, source.owner(local, end - 1)) for public, local in names.items() if local}
    return {public: router for public, router in found.items() if router in routers}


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


def _registrations(module, *methods):
    """Calls to the methods of a router, as (router, method, match)."""
    for match in _CALL.finditer(module.source.code):
        router = _reference(module.source, match[2], match.start(2), match[1])
        if router in module.routers and (match[3] in methods or not methods):
            yield router, match[3], match


def _calls(module):
    """Each registered route as (router, verb, path or None, position)."""
    source = module.source
    for router, method, match in _registrations(module):
        route = source.literal(match.end())
        if method == "route":
            position = source.after(match.end() - 1)
            while verb := _CHAINED.match(source.code, position):
                yield router, verb[1], route, verb.start(1)
                position = source.after(verb.end() - 1)
        elif method != "use" and (route is None or route.startswith(("/", "*"))):
            yield router, method, route, match.start()


def _find_mounts(module, modules):
    source = module.source
    for parent, _, match in _registrations(module, "use"):
        opening = match.end() - 1
        targets = []  # (position, router) of each argument that is a router
        end = source.after(opening) - 1
        for word in re.compile(r"(?<![\w$.])(this\s*\.\s*)?(\w+)").finditer(source.code, opening, end):
            if source.enclosing(word.start()) != opening:
                continue
            if word[2] == "require":
                call = re.compile(r"\s*\(\s*").match(source.code, word.end())
                path = source.literal(call.end()) if call else None
                target = _imported(module, path, "default", modules) if path else None
            else:
                target = _router_named(module, word, modules)
            if target:
                targets.append((word.start(), target))
        # The path is optional: without it, the first argument is a router or a middleware of
        # Express. Anything else may be a path, so the prefix is not known.
        prefix = source.literal(match.end())
        first = re.compile(r"\s*").match(source.code, match.end()).end()
        if prefix is None and (
            any(position == first for position, _ in targets)
            or re.compile(r"express\s*\.\s*\w+\s*\(").match(source.code, first)
        ):
            prefix = ""
        for _, (other, router) in targets:
            other.mounts.setdefault(router, []).append((module, parent, prefix))


def _router_named(module, word, modules):
    """The router that a word of this module stands for, as (module, router), or None."""
    name = word[2]
    router = _reference(module.source, name, word.start(2), word[1])
    if router in module.routers:
        return module, router
    # A parameter with the name of an import is something else.
    top = module.source.owner(name, len(module.source.code) - 1)
    if word[1] or name not in module.imports or router[1] != top:
        return None
    return _imported(module, *module.imports[name], modules)


def _imported(module, target, name, modules):
    """The router that `module` gets when it imports `name` from `target`, or None."""
    other = _resolve(module.source.path.parent, target, modules)
    return (other, other.exports[name]) if other and name in other.exports else None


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


def _prefixes(module, router, modules, seen):
    """Every path where a router answers; None stands for one that cannot be known."""
    key = (module.source.path, router)
    mounts = module.mounts.get(router, [])
    if key in seen or (not mounts and not module.routers[router]):
        return [None]
    if not mounts:
        return [""]
    return [
        None if above is None or prefix is None else _join(above, prefix) if prefix else above
        for parent, parent_router, prefix in mounts
        for above in _prefixes(parent, parent_router, modules, (*seen, key))
    ]


def _join(prefix, route):
    path = f"{prefix.rstrip('/')}/{route.strip('/')}".rstrip("/") or "/"
    return re.sub(r":(\w+)", r"{\1}", path)
