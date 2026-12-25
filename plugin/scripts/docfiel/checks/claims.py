"""Checks what the Markdown claims: commands, paths, links and environment variables.

Three answers, and the middle one is the important one:
- "ok": the facts or the files show that it exists.
- "unverifiable": nothing here proves it or disproves it (a system tool, an external link).
- "error": the facts or the files show that it is false.

Commands are only read, never run, and nothing uses the network.
"""

import itertools
import json
import os
import posixpath
import re
import shlex
import sys
from bisect import bisect
from html.parser import HTMLParser
from urllib.parse import unquote

from docfiel.files import GENERATED_FOLDERS
from docfiel.model import Finding
from docfiel.secrets import is_secret_file

OK, UNKNOWN, ERROR = "ok", "unverifiable", "error"
MAX_BYTES = 1_000_000

SHELLS = {"bash", "sh", "shell", "zsh", "fish"}
CONSOLES = {"console", "shell-session", "shellsession", "terminal", ""}
VARIABLE_BLOCKS = {"env", "dotenv"}

# Commands that claim nothing about the repository.
SILENT = {
    "echo",
    "printf",
    "touch",
    "ls",
    "pwd",
    "clear",
    "exit",
    "true",
    "false",
    "set",
    "sleep",
    "rm",
}
WRAPPERS = {"sudo", "time", "exec", "command", "nohup", "env"}
RUNNERS = {"uv", "poetry", "pipenv", "pdm", "rye"}
FILE_RUNNERS = {
    "bash",
    "sh",
    "zsh",
    "source",
    ".",
    "node",
    "tsx",
    "ts-node",
    "ruby",
    "php",
    "perl",
}
FILE_READERS = {"cp", "mv", "cat", "less"}
SERVERS = {"uvicorn", "gunicorn", "hypercorn"}
PACKAGE_MANAGERS = {"npm", "pnpm", "yarn", "bun"}
# Script names that no package installs as a program: when they are missing, they are missing.
SCRIPT_NAMES = {
    "dev",
    "start",
    "build",
    "test",
    "lint",
    "format",
    "serve",
    "preview",
    "typecheck",
    "deploy",
}
MANAGER_BUILT_IN = {
    "add",
    "audit",
    "cache",
    "config",
    "create",
    "dedupe",
    "dlx",
    "exec",
    "global",
    "help",
    "info",
    "init",
    "link",
    "list",
    "login",
    "ls",
    "outdated",
    "pack",
    "patch",
    "prune",
    "publish",
    "rebuild",
    "remove",
    "rm",
    "set",
    "store",
    "unlink",
    "up",
    "update",
    "upgrade",
    "version",
    "view",
    "why",
    "x",
}
COMPOSE_FILES = (
    "compose.yaml",
    "compose.yml",
    "docker-compose.yaml",
    "docker-compose.yml",
)
# The scan does not read the options of the programs that use them.
OPTION_LIBRARIES = {"click", "typer", "fire", "docopt", "cyclopts"}
COMPOSE_WITH_SERVICES = {
    "up",
    "build",
    "logs",
    "exec",
    "run",
    "start",
    "stop",
    "restart",
    "ps",
    "pull",
    "rm",
    "create",
    "kill",
}
MAKEFILES = ("GNUmakefile", "makefile", "Makefile")
PYTHON_MANIFESTS = ("pyproject.toml", "setup.py", "setup.cfg")

# Variables that belong to the system or to a tool, not to the project.
TOOL_VARIABLES = re.compile(
    r"(?:PATH|HOME|USER|SHELL|LANG|CI|PORT|HOST|DEBUG|NODE_ENV|NODE_OPTIONS|VIRTUAL_ENV)"
    r"|(?:PYTHON|DOCKER|COMPOSE|PIP|UV|NPM|LC|XDG)_?\w*"
)
_VARIABLE = re.compile(r"\$?\{?([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)\}?(?:=.*)?")
_ASSIGNMENT = re.compile(r"([A-Za-z_]\w*)=.*", re.DOTALL)
_PATH = re.compile(r"[\w.+-][\w.@+\[\]()-]*(?:/[\w.@+\[\]()-]+)*+/?")
_SUFFIXES = {
    ".py",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".vue",
    ".svelte",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".rb",
    ".php",
    ".c",
    ".h",
    ".cpp",
    ".cs",
    ".swift",
    ".sh",
    ".sql",
    ".html",
    ".css",
    ".scss",
    ".json",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
    ".txt",
    ".md",
    ".lock",
    ".xml",
    ".svg",
    ".png",
    ".jpg",
    ".example",
}
_FRAMEWORK_NAME = re.compile(
    r"[A-Z]\w*\.js|(?:node|next|nuxt|vue|express|three|d3|p5)\.js"
)
_VERSION = re.compile(r"v?\d+(?:\.(?:\d+|x))*\+?")
_PLACEHOLDER = "\u2026"
# Options whose value is not repeated in a message.
_SENSITIVE = re.compile(
    r"--?(?:[\w-]*(?:token|pass|secret|key|auth|credential|header|cookie|user)[\w-]*|H|u|p|b|e|d|data)",
    re.IGNORECASE,
)
# Pages of GitHub that a relative link can reach from a file of the repository.
_FORGE_PAGE = re.compile(
    r"(?:\.\./)+(?:issues|pulls?|releases|actions|wiki|discussions|security|projects|compare|labels)\b"
)

_CODE = re.compile(r"(?<!`)(`{1,3})(?!`)[^`\n]++\1(?!`)")
_CODE_OR_COMMENT = re.compile(_CODE.pattern + "|<!--")
_ITEM = re.compile(r"[ \t]*(?:(?:[-*+]|\d{1,9}[.)])[ \t]+)+(?=\S)")
_FENCE = re.compile(r"[ \t]*(>[ \t]*)?(`{3,}+|~{3,}+)[ \t]*([^`]*)$")
# What gives access in a URL: the user before the @, and some parameters.
_URL_USER = re.compile(r"//[^\s/?#]{1,500}@")
_URL_SECRET = re.compile(
    r"([?&#;][\w.-]{0,40}(?:token|key|secret|pass|pwd|sig|auth|code|session)[\w.-]{0,40}=)[^\s&#)]+",
    re.IGNORECASE,
)
# Options that take no value: what follows them is an argument of the command.
_PYTEST_FLAGS = re.compile(
    r"-[qvsxl]+|-r[A-Za-z]+|--(?:lf|ff|nf|sw|last-failed|failed-first|stepwise|pdb|no-cov|no-header|no-summary"
    r"|co|collect-only|exitfirst|verbose|quiet|disable-warnings|strict-markers"
    r"|strict-config|strict|cache-clear|doctest-modules|full-trace|showlocals|runxfail|setup-show"
    r"|trace|fixtures|markers|stepwise-skip|new-first|no-showlocals)"
)
_PYTEST_VALUES = {
    *(
        "-k",
        "-m",
        "-p",
        "-n",
        "-c",
        "-o",
        "-W",
        "--tb",
        "--maxfail",
        "--durations",
        "--color",
    ),
    *(
        "--ignore",
        "--ignore-glob",
        "--deselect",
        "--rootdir",
        "--confcutdir",
        "--basetemp",
    ),
    *("--junitxml", "--junit-xml", "--cov-report", "--cov-config", "--cov-fail-under"),
    *(
        "--timeout",
        "--dist",
        "--log-level",
        "--log-cli-level",
        "--log-file",
        "--reruns",
        "--import-mode",
    ),
}
_RUNNER_FLAGS = re.compile(
    r"-[euxv]+|--(?:watch|inspect|inspect-brk|test|enable-source-maps|no-warnings|trace-warnings)"
)
_RUNNER_VALUES = {
    "-r",
    "--require",
    "--import",
    "--loader",
    "--experimental-loader",
    "-C",
    "--conditions",
    "-o",
    "-eo",
    "-euo",
    "-euxo",
    "-O",
    "-I",
}
_COMPOSE_FLAGS = re.compile(
    r"-[dVfqasPiTy]+|--(?:yes|attach-dependencies|abort-on-container-failure|menu|dry-run"
    r"|with-dependencies|check|print|orphans|no-trunc|detach|build|no-build|force-recreate|no-recreate|no-deps|remove-orphans|wait"
    r"|watch|no-log-prefix|no-color|abort-on-container-exit|always-recreate-deps|renew-anon-volumes"
    r"|quiet-pull|no-start|follow|timestamps|no-cache|push|force|stop|volumes|all|quiet|services"
    r"|ignore-pull-failures|include-deps|rm|interactive|tty|no-TTY|service-ports|use-aliases|privileged)"
)
# The same for the commands that take several services.
_COMPOSE_LIST_VALUES = {
    *("-t", "--timeout", "--wait-timeout", "--scale", "--signal", "--pull", "--policy"),
    *(
        "-n",
        "--tail",
        "--since",
        "--until",
        "--index",
        "--progress",
        "--format",
        "--filter",
    ),
    *(
        "--status",
        "--exit-code-from",
        "--attach",
        "--no-attach",
        "--build-arg",
        "--memory",
    ),
    *("-m", "--ssh", "--builder"),
}
_COMPOSE_TTY = re.compile(r"-[dfiTt]*t[dfiTt]*")  # in `up` and `stop`, -t is a time
_COMPOSE_VALUES = {
    "--name",
    "--entrypoint",
    "-e",
    "--env",
    "-u",
    "--user",
    "-w",
    "--workdir",
    "-v",
    "--volume",
    "-p",
    "--publish",
    "-l",
    "--label",
    "--env-file",
    "--cap-add",
    "--cap-drop",
    "--index",
    "--pull",
}
_COMPOSE_GLOBAL_VALUES = {
    "-f",
    "--file",
    "-p",
    "--project-name",
    "--profile",
    "--env-file",
    "--project-directory",
    "--ansi",
    "--parallel",
    "--progress",
}


def without_credentials(text):
    """The text, without what gives access in its URLs."""
    text = _URL_USER.sub(f"//{_PLACEHOLDER}@", text)
    return _URL_SECRET.sub(r"\1" + _PLACEHOLDER, text)


def read_markdown(text):
    """Return the prose of a text, and its fenced blocks: (language, first line, lines).

    In the prose, comments and blocks are blank and everything else keeps its place. A block that
    nobody closes ends with the quote or the list item that holds it, as on GitHub.
    """
    prose, blocks, items = [], [], []
    fence, quoted, holder, in_comment = None, False, 0, False
    for number, line in enumerate(text.split("\n"), 1):
        if not in_comment:
            body = line.lstrip()
            indent = _width(line[: len(line) - len(body)])
            if fence and body and (indent < holder or (quoted and body[0] != ">")):
                fence = None
            if fence is None:
                while body and items and indent < items[-1]:
                    items.pop()
                item = _ITEM.match(line)
                if item:
                    items.append(_width(item[0]))
                mark = _FENCE.match(line, item.end() if item else 0)
                if mark:
                    quoted, fence = bool(mark[1]), mark[2]
                    # Four spaces outside a list are not a fence: at least, keep it short.
                    holder = items[-1] if items else indent if indent > 3 else 0
                    language = re.split(r"[\s{,]", mark[3].strip().lower())[0]
                    blocks.append((language, number + 1, []))
            else:
                mark = _FENCE.match(line)
                if mark and mark[2].startswith(fence) and not mark[3].strip():
                    fence = None
                else:
                    content = re.sub(r"^[ \t]*>[ \t]?", "", line) if quoted else line
                    blocks[-1][2].append(content)
                    mark = True
            if mark:
                prose.append(" " * len(line))
                continue
        line, in_comment = _without_comments(line, in_comment)
        prose.append(line)
    return "\n".join(prose), blocks


def without_code(prose):
    return _CODE.sub(_blank, prose)


def _width(text):
    return len(text.expandtabs(4))


def _without_comments(line, inside):
    """Blank the comments of a line. `inside` says whether one is open before it, and after it."""
    kept, position = [], 0
    while position < len(line):
        if inside:
            end = line.find("-->", position)
            stop = len(line) if end < 0 else end + 3
            kept.append(" " * (stop - position))
            inside = end < 0
        else:
            match = _CODE_OR_COMMENT.search(line, position)
            inside = bool(match) and match[0] == "<!--"
            stop = match.start() if inside else match.end() if match else len(line)
            kept.append(line[position:stop])
        position = stop
    return "".join(kept), inside


def check(root, docs, facts):
    """Yield one finding per claim of the documents."""
    repo = _Repo(root, facts)
    for doc in docs:
        text = (root / doc).read_text(encoding="utf-8-sig", errors="replace")
        claims = _Document(repo, doc.as_posix(), text).claims()
        seen = set()
        for line, verdict, message in sorted(claims, key=lambda claim: claim[0]):
            if (line, message) not in seen:
                seen.add((line, message))
                yield _finding(doc.as_posix(), line, verdict, message)


def _finding(file, line, verdict, message):
    message = without_credentials(message)
    if verdict == UNKNOWN:
        return Finding("claims", "warning", file, line, message, "unverifiable")
    return Finding("claims", verdict, file, line, message, "exists")


# --- What the repository has -----------------------------------------------------------------


class _Repo:
    def __init__(self, root, facts):
        self.root = root.resolve()
        self.files, self.folders, self.by_name = set(), {""}, {}
        self._walk()
        self._words = None
        self._values, self._unread = {}, set()
        self.scripts, self.options, self._open_options = {}, {}, set()
        for fact in facts:
            if fact.value is None:
                self._unread.add(fact.kind)
                if fact.kind == "option":
                    self._open_options.add(fact.file)
                continue
            self._values.setdefault(fact.kind, set()).add(fact.value)
            if fact.kind == "option":
                self.options.setdefault(fact.file, set()).add(fact.value)
            if fact.kind == "script":
                self.scripts.setdefault(posixpath.dirname(fact.file), set()).add(
                    fact.value
                )
        self.dependencies = {
            _package(name) for name in self._values.get("dependency", ())
        }

    def _walk(self):
        for folder, folders, files in os.walk(self.root):
            folders[:] = [
                f for f in folders if f != ".git" and f not in GENERATED_FOLDERS
            ]
            base = os.path.relpath(folder, self.root).replace(os.sep, "/")
            base = "" if base == "." else base + "/"
            for name in [*folders, *files]:
                full = os.path.join(folder, name)
                if os.path.islink(full) and not self._holds(full):
                    continue
                (self.folders if os.path.isdir(full) else self.files).add(base + name)
                self.by_name.setdefault(name, []).append(base + name)

    def _holds(self, link):
        try:
            target = os.path.realpath(link, strict=True)
        except OSError:
            return False
        return target.startswith(str(self.root) + os.sep)

    def has(self, kind, value):
        return value in self._values.get(kind, ())

    def could_not_read(self, kind):
        return kind in self._unread

    def with_options(self, found, args, home=None):
        """Lower the verdict `found` when the program does not have the options of `args`.

        `home` is the file or the folder of the program.
        """
        args = args[: args.index("--")] if "--" in args else args
        used = [arg.partition("=")[0] for arg in args if re.match(r"--?[A-Za-z]", arg)]
        used = [
            option for option in used if option not in ("-h", "--help", "--version")
        ]
        anywhere = set().union(*self.options.values())
        if home is None:
            known = anywhere
            is_open = bool(self._open_options or OPTION_LIBRARIES & self.dependencies)
        else:
            files = [f for f in self.options if f == home or f.startswith(home + "/")]
            known = set().union(*(self.options[file] for file in files))
            is_open = any(
                f == home or f.startswith(home + "/") for f in self._open_options
            )
            if f"{home}/__main__.py" in self.files:
                # A script of the same folder says nothing about the options of the package.
                main = self.text(home + "/__main__.py")
                own = [f for f in files if _names_module(main, f)]
                is_open = is_open or not own
        for option in used:
            # argparse accepts the start of a long option.
            if option in known or (
                option.startswith("--") and any(k.startswith(option) for k in known)
            ):
                continue
            if (
                not known
                or is_open
                or option in anywhere
                or re.fullmatch(r"-\w{2,}", option)
            ):
                return (
                    UNKNOWN,
                    f"{found[1]}, but the option {option} could not be checked",
                )
            return ERROR, f"the option {option} does not exist"
        return found

    def package(self, name):
        """The folder of the package of a workspace, by its name or its path, or None."""
        path = posixpath.normpath(name)
        if posixpath.join(path, "package.json") in self.files:
            return path
        manifests = [
            full for full in self.by_name.get("package.json", ()) if full in self.files
        ]
        for manifest in manifests:
            try:
                content = json.loads(self.text(manifest))
            except (ValueError, RecursionError):
                continue
            if isinstance(content, dict) and content.get("name") == name:
                return posixpath.dirname(manifest)
        return None

    def exists(self, path):
        return path in self.files or path in self.folders

    def ends_with(self, path):
        """True when some file or folder of the repository ends in `path`."""
        return any(
            full == path or full.endswith("/" + path)
            for full in self.by_name.get(posixpath.basename(path), ())
        )

    def text(self, path):
        full = self.root / path
        try:
            if full.stat().st_size > MAX_BYTES:
                return ""
            return full.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return ""

    def mentions(self, name):
        """True when a file that is not a document has this name in capitals."""
        if self._words is None:
            self._words = set()
            for path in self.files:
                if not path.lower().endswith((".md", ".mdx")) and not is_secret_file(
                    path
                ):
                    self._words.update(
                        re.findall(r"[A-Z][A-Z0-9_]{2,}", self.text(path))
                    )
        return name in self._words

    def find(self, folder, path):
        """Look for `path` from `folder`: the verdict, and why."""
        if _is_open(path) or path.startswith(("/", "~")) or "://" in path:
            return UNKNOWN, f"{path} cannot be checked in the repository"
        full = _join(folder, path)
        if full is None:
            return UNKNOWN, f"{path} is outside the repository"
        if self.exists(full):
            return OK, f"{path} exists"
        if _is_generated(full) or is_secret_file(full):
            return UNKNOWN, f"{path} is not part of the repository"
        return ERROR, f"{path} does not exist"

    def find_any(self, folder, names, what):
        if any(_join(folder, name) in self.files for name in names):
            return OK, f"there is a {what}"
        return ERROR, f"there is no {what} in {folder or 'the root'}"


def _join(folder, path):
    """The path from the root, or None when it leaves the repository."""
    full = posixpath.normpath(posixpath.join(folder, path))
    if full == ".." or full.startswith(("../", "/")):
        return None
    return "" if full == "." else full


def _names_module(code, file):
    """True when `code`, the __main__.py of a package, is `file` or names it."""
    name = posixpath.splitext(posixpath.basename(file))[0]
    return name == "__main__" or bool(re.search(rf"\b{re.escape(name)}\b", code))


def _is_generated(path):
    return any(part in GENERATED_FOLDERS for part in path.split("/"))


def _is_open(word):
    """True when the reader or the shell completes the word."""
    return (
        _PLACEHOLDER in word or "..." in word or any(char in word for char in "$*{}<>`")
    )


def _package(name):
    return re.sub(r"[-_.]+", "-", name).lower()


# --- What a document says --------------------------------------------------------------------


class _Document:
    def __init__(self, repo, name, text):
        self.repo = repo
        self.name = name
        self.folder = posixpath.dirname(name)
        self.prose, self.blocks = read_markdown(text)
        self.breaks = [match.start() for match in re.finditer("\n", text)]

    def line(self, position):
        return bisect(self.breaks, position - 1) + 1 if position else 1

    def claims(self):
        yield from self._links(without_code(self.prose))
        yield from self._inline()
        shell = _Shell(self.repo)
        for language, start, lines in self.blocks:
            if language in VARIABLE_BLOCKS:
                for number, line in enumerate(lines, start):
                    match = _ASSIGNMENT.fullmatch(line.strip().removeprefix("export "))
                    if match:
                        yield number, *_variable(self.repo, match[1])
            elif language in SHELLS or language in CONSOLES:
                shell.new_block()
                for number, command in _command_lines(language, start, lines):
                    for verdict, message in shell.read(command):
                        yield number, verdict, message

    def _inline(self):
        for match in re.finditer(r"(?<!`)`([^`\n]{1,300}+)`(?!`)", self.prose):
            code, line = match[1].strip(), self.line(match.start())
            variable = _VARIABLE.fullmatch(code)
            if variable:
                yield line, *_variable(self.repo, variable[1])
            elif re.search(r"\s", code):
                words = code.removeprefix("$ ").split()
                if len(words) > 1 and _is_known_command(words):
                    for verdict, message in _Shell(self.repo).read(
                        code.removeprefix("$ ")
                    ):
                        yield line, verdict, message
            elif _PATH.fullmatch(code):
                verdict = self._path(code)
                if verdict:
                    yield line, *verdict

    def _path(self, path):
        """The verdict on a path in inline code, or None when it does not look like one."""
        repo, name = self.repo, posixpath.basename(path.rstrip("/"))
        is_file = posixpath.splitext(name)[1].lower() in _SUFFIXES
        if is_secret_file(name):
            return None
        if any(repo.exists(_join(base, path) or "?") for base in (self.folder, "")):
            return (OK, f"{path} exists") if is_file or "/" in path else None
        if not is_file and not path.endswith("/"):
            return None
        if repo.ends_with(path.rstrip("/")):
            return OK, f"{path} exists"
        if "/" not in path:
            if _FRAMEWORK_NAME.fullmatch(path):
                return None
            return (
                UNKNOWN,
                f"No file is called {path}: it may be one that the reader creates",
            )
        if _is_generated(path):
            return UNKNOWN, f"{path} is not part of the repository"
        return ERROR, f"{path} does not exist"

    # Links

    def _links(self, text):
        for match in re.finditer(
            r"\]\(\s{0,9}+<?((?:[^\s()<>]|\([^\s()<>]{0,200}+\)){1,1000}+)", text
        ):
            yield self.line(match.start()), *self._link(match[1])
        for match in re.finditer(
            r"^ {0,3}\[(?!\^)[^\]\n]{1,300}+\]:[ \t]*<?([^\s>]++)", text, re.MULTILINE
        ):
            yield self.line(match.start()), *self._link(match[1])
        parser = _LinkParser()
        parser.feed(text)
        parser.close()
        for line, target in parser.targets:
            yield line, *self._link(target)

    def _link(self, target):
        shown = _short(target)
        if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//", target):
            return UNKNOWN, f"External link not checked: {shown}"
        path, _, anchor = target.partition("#")
        path = unquote(path.partition("?")[0])
        if not path:
            full = self.name
        elif path.startswith("/"):
            full = _join("", path.lstrip("/"))
        else:
            full = _join(self.folder, path)
        if full is None:
            if _FORGE_PAGE.match(path):
                return UNKNOWN, f"Link to a page of the forge, not checked: {shown}"
            return ERROR, f"The link leaves the repository: {shown}"
        if not self.repo.exists(full):
            if _is_generated(full) or is_secret_file(full):
                return (
                    UNKNOWN,
                    f"The link goes to a file that is not part of the repository: {shown}",
                )
            return ERROR, f"Broken link: {shown} does not exist"
        if anchor and full.lower().endswith(".md"):
            text = self.repo.text(full)
            if unquote(anchor).lower().removeprefix("user-content-") not in _anchors(
                text
            ):
                return ERROR, f"Broken link: {shown} has no such section"
        return OK, f"The link exists: {shown}"


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def set_cdata_mode(self, *args, **kwargs):
        """Do nothing: a stray <script> must not hide the rest of the document."""

    def handle_starttag(self, tag, attrs):
        found = [value for name, value in attrs if name in ("href", "src") and value]
        found += [
            part.split()[0]
            for name, value in attrs
            if name == "srcset" and value
            for part in value.split(",")
            if part.strip()
        ]
        for target in found:
            # The check "visuals" reports the local SVG images.
            if tag == "a" or not re.search(
                r"\.svg(?:[?#]|$)", target.strip(), re.IGNORECASE
            ):
                self.targets.append((self.getpos()[0], target.strip()))


def _anchors(text):
    """The anchors GitHub gives to the headings of a document, and those written in HTML."""
    prose, _ = read_markdown(text)
    found, times = (
        set(re.findall(r"\b(?:id|name)=[\"']([^\"'\n]{1,300}+)[\"']", prose.lower())),
        {},
    )
    lines = prose.split("\n")
    for line, following in zip(lines, [*lines[1:], ""], strict=True):
        heading = re.match(r" {0,3}#{1,6}[ \t]+(.*)", line)
        if heading:
            title = heading[1].rstrip().rstrip("#")
        elif line.strip() and re.fullmatch(r" {0,3}(?:=+|-+)\s*", following):
            title = line
        else:
            continue
        title = re.sub(r"!?\[([^\]]{0,300}+)\]\([^)]{0,1000}+\)", r"\1", title)
        title = re.sub(r"<[^>]{0,1000}+>", "", title).strip().lower()
        slug = re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
        count = times.get(slug, 0)
        times[slug] = count + 1
        found.add(f"{slug}-{count}" if count else slug)
    return found


def _blank(match):
    return re.sub(r"[^\n]", " ", match[0])


def _variable(repo, name):
    if repo.has("env_var", name):
        return OK, f"The variable {name} exists"
    if TOOL_VARIABLES.fullmatch(name):
        return UNKNOWN, f"The variable {name} belongs to a tool or to the system"
    if repo.mentions(name) or repo.could_not_read("env_var"):
        return (
            UNKNOWN,
            f"{name} could not be confirmed as a variable that the project reads",
        )
    return ERROR, f"The project does not use the variable {name}"


# --- Commands --------------------------------------------------------------------------------


def _command_lines(language, start, lines):
    """Yield (line number, command), with continued lines joined and here-documents left out."""
    prompts = [line.lstrip().startswith("$ ") for line in lines]
    only_prompts = any(prompts) or (language in CONSOLES and language != "")
    only_known = (
        not only_prompts and language == ""
    )  # it may be the output of a program
    last = {line.strip(): number for number, line in enumerate(lines, start)}
    pending, first, until = "", 0, None
    for number, (line, prompt) in enumerate(zip(lines, prompts, strict=True), start):
        if until is not None:
            until = None if line.strip() == until else until
            continue
        if not pending:
            if only_prompts and not prompt:
                continue
            if only_known and not _is_known_command(line.split()):
                continue
            first = number
        line = line.strip().removeprefix("$ ")
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        command, pending = pending + line, ""
        here = re.search(
            r"(?<!<)<<(?!<)-?\s*\\?[\"']?([\w.:@%+-]+)",
            re.sub(r"(?:^|\s)#.*", "", command),
        )
        if here and last.get(here[1], 0) > number:
            until = here[1]
            command = command[: here.start()]
        yield first, command
    if pending:
        yield first, pending


class _Shell:
    """Follows the folder of the commands of a document, without running them."""

    def __init__(self, repo):
        self.repo = repo
        self.folders = [""]  # where the reader can be: any of them is enough
        self.previous = [""]  # where `cd -` goes
        self.visited = []
        self.created, self.cloned = set(), {repo.root.name}

    def new_block(self):
        # A new block may go on from the last one, or be another terminal at the root.
        self.visited += [
            folder for folder in self.folders if folder not in ("", *self.visited)
        ]
        self.folders = ["", *self.visited]

    def read(self, line):
        """Yield (verdict, message) for each claim of a line."""
        line = re.sub(r"(?:^|\s)#.*", "", line)
        line = re.sub(r"<[A-Za-z][\w .-]{0,60}>", _PLACEHOLDER, line)
        lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
        lexer.commenters = ""
        lexer.whitespace_split = True
        try:
            words = list(lexer)
        except ValueError:
            yield (
                UNKNOWN,
                f"Command not read, its quotes are not closed: {_shown(line.split()[:1])}",
            )
            return
        command, outer, skip = [], [], False
        for word in [*words, ";"]:
            if not word or set(word) - set("();<>|&"):
                if not skip:
                    command.append(word)
                skip = False
                continue
            if "<" in word or ">" in word:
                skip = True  # the file of a redirection
                continue
            skip = False
            if command:
                yield from self._command(command)
                command = []
            for char in word:
                if char == "(":
                    outer.append(self.folders)
                elif char == ")" and outer:
                    self.folders = outer.pop()

    def _command(self, words):
        exported = words[0] == "export"
        words = words[1:] if exported else words
        names = []
        while words and (match := _ASSIGNMENT.fullmatch(words[0])):
            names.append(match[1])
            words = words[1:]
        # An assignment alone is a variable of the shell, not of the project.
        if exported or words:
            for name in names:
                if name.isupper():
                    yield _variable(self.repo, name)
        while words and words[0] in WRAPPERS:
            words = words[1:]
        if not words or exported or words[0] in SILENT:
            return
        if words[0] == "cd":
            yield from self._enter(words)
            return
        if words[0] == "mkdir":
            self.created.update(
                posixpath.normpath(word)
                for word in words[1:]
                if not word.startswith("-")
            )
            return
        if words[:2] == ["git", "clone"]:
            targets = [word for word in words[2:] if not word.startswith("-")]
            if targets:
                self.cloned.add(
                    posixpath.basename(targets[-1].rstrip("/")).removesuffix(".git")
                )
        yield self._best(words, lambda folder: _verify(self.repo, folder, words))

    def _enter(self, words):
        target = words[1] if len(words) > 1 else "~"
        if target == "-":
            self.folders, self.previous = self.previous, self.folders
            return
        self.previous = self.folders
        if target.rstrip("/") in self.cloned:
            self.folders = [""]
            return
        if posixpath.normpath(target) in self.created:
            self.folders = []
            yield UNKNOWN, f"{_shown(words)}: a folder that the reader creates"
            return
        verdict, message = self._best(
            words, lambda folder: self._folder(folder, target)
        )
        found = [_join(folder, target) for folder in self.folders]
        self.folders = [folder for folder in found if folder in self.repo.folders]
        yield verdict, message

    def _folder(self, folder, target):
        verdict, why = self.repo.find(folder, target)
        if verdict == OK and _join(folder, target) not in self.repo.folders:
            return ERROR, f"{target} is not a folder"
        return verdict, why

    def _best(self, words, verify):
        """The best verdict among the folders where the reader can be."""
        found = [verify(folder) for folder in self.folders]
        for wanted in (OK, UNKNOWN, ERROR):
            for verdict, why in found:
                if verdict == wanted:
                    return verdict, f"{_shown(words)}: {why}"
        return UNKNOWN, f"{_shown(words)}: its folder is not known"


def _verify(repo, folder, words):
    """The verdict on one command run from `folder`, and why."""
    name, args = words[0], words[1:]
    if _is_open(name):
        return UNKNOWN, "it depends on what the reader writes"
    if name in PACKAGE_MANAGERS:
        return _package_manager(repo, folder, name, args)
    if name in ("npx", "bunx"):
        return _installed(repo, _positional(args))
    if re.fullmatch(r"python[\d.]*|py", name):
        return _python(repo, folder, args)
    if name in ("pip", "pip3"):
        return _pip(repo, folder, args)
    if name in RUNNERS:
        return _runner(repo, folder, name, args)
    if name == "pytest":
        return _pytest(repo, folder, args)
    if name in SERVERS:
        return _server(repo, folder, args)
    if name in FILE_RUNNERS:
        return _run_file(repo, folder, name, args)
    if name in FILE_READERS:
        files = _positional(args)
        files = files[:-1] if name in ("cp", "mv") else files
        return _worst(repo.find(folder, file) for file in files)
    if name in ("make", "gmake"):
        return _make(repo, folder, args)
    if name in ("docker", "docker-compose"):
        return _docker(repo, folder, name, args)
    if "/" in name:
        return repo.find(folder, name)
    if repo.has("command", name):
        return repo.with_options((OK, f"{name} is a command of the project"), args)
    return _installed(repo, [name])


def _worst(found):
    found = list(found)
    for wanted in (ERROR, UNKNOWN, OK):
        for verdict, why in found:
            if verdict == wanted:
                return verdict, why
    return UNKNOWN, "it names no file"


def _installed(repo, names):
    if names and _package(names[0]) in repo.dependencies:
        return OK, f"{names[0]} is a dependency"
    return UNKNOWN, "it is not part of the repository"


def _positional(args, with_value=()):
    """The arguments that are not options. `with_value` lists the options that take the next one."""
    found, skip = [], False
    for arg in args:
        if skip:
            skip = False
        elif arg in with_value:
            skip = True
        elif not arg.startswith("-"):
            found.append(arg)
    return found


def _arguments(args, flags, with_value):
    """The arguments that are not options, each with whether it is sure that no option takes it."""
    found, before = [], ""
    for arg in args:
        if arg == "--":
            before = ""
            continue
        if not arg.startswith("-") and before not in with_value:
            found.append((arg, _takes_no_value(before, flags)))
        before = arg
    return found


def _first_argument(args, flags, with_value):
    """The first argument that is not an option, and whether it is sure that no option takes it."""
    before = ""
    for arg in args:
        if arg == "--":
            before = ""
        elif arg.startswith("-"):
            before = arg
        elif before in with_value:
            before = ""
        else:
            return arg, _takes_no_value(before, flags)
    return None, True


def _takes_no_value(option, flags):
    return not option.startswith("-") or "=" in option or bool(flags.fullmatch(option))


def _option(args, *names):
    """The values of an option, as `-f x`, `--file x` or `--file=x`."""
    found = [value for option, value in itertools.pairwise(args) if option in names]
    return found + [
        arg.partition("=")[2]
        for arg in args
        if "=" in arg and arg.partition("=")[0] in names
    ]


def _package_manager(repo, folder, manager, args):
    args = args[: args.index("--")] if "--" in args else args
    folders = ("--prefix", "-C", "--cwd", "--dir")
    packages = ("--workspace", "--filter", "-F", *(["-w"] if manager == "npm" else []))
    for target in _option(args, *folders)[:1]:
        verdict, why = repo.find(folder, target)
        if verdict != OK:
            return verdict, why
        folder = _join(folder, target)
    named = _option(args, *packages)
    names = _positional(args, (*folders, *packages))
    if names[:1] == ["workspace"] and manager == "yarn":
        named, names = names[1:2], names[2:]
    for package in named[:1]:
        if _is_open(package) or package.startswith("!"):
            return UNKNOWN, "it chooses the packages with a pattern"
        folder = repo.package(package)
        if folder is None:
            return ERROR, f"there is no package {package}"
    action = names[0] if names else "install"
    if action in ("install", "i", "ci"):
        if len(names) > 1:
            return UNKNOWN, "it installs a package from outside the repository"
        verdict = repo.find_any(folder, ["package.json"], "package.json")
        if verdict[0] == OK and action == "ci" and manager == "npm":
            return repo.find_any(
                folder, ["package-lock.json", "npm-shrinkwrap.json"], "lock file of npm"
            )
        return verdict
    is_run = action in ("run", "run-script")
    if is_run and len(names) < 2:
        return UNKNOWN, "it names no script"
    script = names[1] if is_run else {"t": "test"}.get(action, action)
    is_short = not is_run and script not in ("start", "test", "stop", "restart")
    if is_short and (manager == "npm" or script in MANAGER_BUILT_IN):
        return UNKNOWN, "it is not a script of the project"
    if _is_open(script):
        return UNKNOWN, "it depends on what the reader writes"
    known = script in repo.scripts.get(folder, ())
    if known:
        return OK, f"the script {script} exists"
    if repo.could_not_read("script"):
        return UNKNOWN, "some scripts could not be read"
    if not is_run and manager != "npm" and script not in SCRIPT_NAMES:
        if manager == "bun" and repo.find(folder, script)[0] == OK:
            return OK, f"{script} exists"
        return _installed(repo, [script])
    where = posixpath.join(folder, "package.json")
    return ERROR, f"the script {script} does not exist in {where}"


def _python(repo, folder, args):
    while args and args[0].startswith("-") and args[0] not in ("-m", "-c"):
        args = args[2:] if args[0] in ("-W", "-X") else args[1:]
    if args[:1] == ["-m"] and len(args) > 1:
        if args[1] == "pip":
            return _pip(repo, folder, args[2:])
        if args[1] in SERVERS:
            return _server(repo, folder, args[2:])
        if args[1] == "pytest":
            return _pytest(repo, folder, args[2:])
        found, home = (
            _module(repo, folder, args[1]),
            _module_home(repo, folder, args[1]),
        )
        return repo.with_options(found, args[2:], home) if home else found
    if not args or args[0] == "-c" or _VERSION.fullmatch(args[0]):
        return UNKNOWN, "it runs no file"
    found = repo.find(folder, args[0])
    return (
        repo.with_options(found, args[1:], _join(folder, args[0]))
        if found[0] == OK
        else found
    )


def _module_home(repo, folder, module):
    """The file or the folder of a module of the repository, or None."""
    for base in (folder, posixpath.join(folder, "src")):
        full = posixpath.join(base, module.replace(".", "/"))
        for home in (full, full + ".py"):
            if home in repo.folders or home in repo.files:
                return home
    return None


def _pytest(repo, folder, args):
    found = []
    for arg, is_sure in _arguments(args, _PYTEST_FLAGS, _PYTEST_VALUES):
        file = arg.partition("::")[0]
        verdict, why = repo.find(folder, file)
        if verdict == ERROR and not is_sure:
            if "/" not in file and not file.endswith(".py"):
                continue  # a word after an option that nobody knows is its value
            verdict, why = (
                UNKNOWN,
                "its files could not be told from the value of an option",
            )
        found.append((verdict, why))
    if found and _worst(found)[0] != OK:
        return _worst(found)
    return _installed(repo, ["pytest"])


def _module(repo, folder, module):
    if _is_open(module):
        return UNKNOWN, "it depends on what the reader writes"
    top, path = module.split(".")[0], module.replace(".", "/")
    for base in (folder, posixpath.join(folder, "src")):
        full = posixpath.join(base, path)
        if full + ".py" in repo.files or full in repo.folders:
            return OK, f"the module {module} exists"
        if (
            posixpath.join(base, top) in repo.folders
            or posixpath.join(base, top + ".py") in repo.files
        ):
            return ERROR, f"the module {module} does not exist"
    if top in sys.stdlib_module_names:
        return OK, f"{top} is part of Python"
    return _installed(repo, [top])


def _pip(repo, folder, args):
    if args[:1] != ["install"]:
        return UNKNOWN, "it is not part of the repository"
    checks = [
        repo.find(folder, file)
        for file in _option(args, "-r", "--requirement", "-c", "--constraint")
    ]
    values = ("-r", "--requirement", "-c", "--constraint", "-e", "--editable")
    for target in [*_option(args, "-e", "--editable"), *_positional(args[1:], values)]:
        target = target.partition("[")[0]
        if target == "." or target.startswith(("./", "../")):
            project = _join(folder, target)
            if project is None:
                checks.append((UNKNOWN, f"{target} is outside the repository"))
            else:
                checks.append(
                    repo.find_any(project, PYTHON_MANIFESTS, "Python project")
                )
        else:
            checks.append(
                (UNKNOWN, "it installs a package from outside the repository")
            )
    return _worst(checks)


def _runner(repo, folder, runner, args):
    if runner == "uv" and args[:1] == ["pip"]:
        return _pip(repo, folder, args[1:])
    if args[:1] == ["run"]:
        with_value = {
            "--with",
            "--python",
            "-p",
            "--extra",
            "--group",
            "--directory",
            "--project",
        }
        args = args[1:]
        if _option(args, "--directory", "--project"):
            return UNKNOWN, "it runs in another folder"
        while args and args[0].startswith("-"):
            args = args[2:] if args[0] in with_value else args[1:]
        if not args:
            return UNKNOWN, "it runs nothing"
        if args[0].endswith(".py"):
            return _python(repo, folder, args)
        return _verify(repo, folder, args)
    if args[:1] in (["sync"], ["lock"], ["install"]):
        if len(_positional(args)) > 1:
            return UNKNOWN, "it installs a package from outside the repository"
        manifest = "Pipfile" if runner == "pipenv" else "pyproject.toml"
        return repo.find_any(folder, [manifest], manifest)
    return UNKNOWN, "it is not part of the repository"


def _server(repo, folder, args):
    for arg in _positional(args):
        if re.fullmatch(r"[A-Za-z_][\w.]*:[A-Za-z_]\w*(?:\(\))?", arg):
            for base in _option(args, "--app-dir", "--chdir")[:1]:
                folder = _join(folder, base) or folder
            verdict, why = _module(repo, folder, arg.partition(":")[0])
            # A server always loads the application of the project.
            return (
                (ERROR, f"the module {arg.partition(':')[0]} does not exist")
                if verdict == UNKNOWN
                else (verdict, why)
            )
    return UNKNOWN, "it names no application"


def _run_file(repo, folder, runner, args):
    if runner == "tsx" and args[:1] == ["watch"]:
        args = args[1:]
    if runner in ("bash", "sh", "zsh") and args[:1] == ["-s"]:
        return UNKNOWN, "it reads the script from another command"
    if not args or args[0] in ("-c", "-e", "-p", "--eval", "--version", "-v"):
        return UNKNOWN, "it runs no file"
    file, is_sure = _first_argument(args, _RUNNER_FLAGS, _RUNNER_VALUES)
    if not file or _VERSION.fullmatch(file):
        return UNKNOWN, "it runs no file"
    verdict = repo.find(folder, file)
    if verdict[0] == ERROR and repo.find(folder, file + ".js")[0] == OK:
        return OK, f"{file}.js exists"
    if verdict[0] == ERROR and not is_sure:
        return UNKNOWN, "its file could not be told from the value of an option"
    return verdict


def _make(repo, folder, args):
    for target in _option(args, "-C", "--directory")[:1]:
        verdict, why = repo.find(folder, target)
        if verdict != OK:
            return verdict, why
        folder = _join(folder, target)
    names = _option(args, "-f", "--file") or MAKEFILES
    makefile = next(
        (path for name in names if (path := _join(folder, name)) in repo.files), None
    )
    if makefile is None:
        return ERROR, f"there is no {names[-1]} in {folder or 'the root'}"
    text = repo.text(makefile)
    known = set()
    for line in re.findall(r"^([^\s:=#][^:=#\n]*)::?(?!=)", text, re.MULTILINE):
        known.update(line.split())
    options = ("-C", "--directory", "-f", "--file", "-j")
    for target in _positional(args, options):
        if "=" in target or target in known:
            continue
        if _is_open(target) or re.search(
            r"^-?include\s|^[^\n:]*%[^\n:]*:", text, re.MULTILINE
        ):
            return UNKNOWN, f"the target {target} could not be found in {makefile}"
        return ERROR, f"the target {target} does not exist in {makefile}"
    return OK, f"it exists in {makefile}"


def _compose(repo, folder, args):
    start = 0
    while start < len(args) and args[start].startswith("-"):
        start += 2 if args[start] in _COMPOSE_GLOBAL_VALUES else 1
    files = _option(args[:start], "-f", "--file")
    if files:
        verdict, why = _worst(repo.find(folder, file) for file in files)
    else:
        verdict, why = repo.find_any(folder, COMPOSE_FILES, "Compose file")
    if verdict != OK:
        return verdict, why
    action, args = "".join(args[start : start + 1]), args[start + 1 :]
    if action not in COMPOSE_WITH_SERVICES:
        return verdict, why
    unsure = []
    used = [_join(folder, file) for file in files or COMPOSE_FILES]
    texts = [repo.text(file) for file in used if file in repo.files]
    known = set().union(*map(_services, texts))
    if action in ("exec", "run"):
        args = ["-i" if _COMPOSE_TTY.fullmatch(arg) else arg for arg in args]
        service, is_sure = _first_argument(args, _COMPOSE_FLAGS, _COMPOSE_VALUES)
        if not is_sure and service not in known:
            return UNKNOWN, "its service could not be told from the value of an option"
        services = [service] if service else []
    else:
        if action == "kill":
            args = ["--signal" if arg == "-s" else arg for arg in args]
        if action == "rm":
            args = ["-f" if arg == "-v" else arg for arg in args]
        if action == "logs":
            args = ["-f" if _COMPOSE_TTY.fullmatch(arg) else arg for arg in args]
        found = _arguments(args, _COMPOSE_FLAGS, _COMPOSE_LIST_VALUES)
        services = [name for name, is_sure in found if is_sure]
        unsure = [name for name, is_sure in found if not is_sure and name not in known]
    for service in services:
        if service in known:
            continue
        if _is_open(service) or any(
            re.search(r"^include:", text, re.MULTILINE) for text in texts
        ):
            return UNKNOWN, f"the service {service} could not be found"
        return ERROR, f"the service {service} does not exist"
    if unsure:
        return UNKNOWN, "its services could not be told from the value of an option"
    return OK, why


def _services(text):
    """The names under `services:` in a Compose file, without a YAML parser."""
    found, indent = set(), None
    inside = False
    for line in text.split("\n"):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        depth = len(line) - len(line.lstrip())
        if depth == 0:
            inside, indent = line.startswith("services:"), None
        elif inside:
            indent = depth if indent is None else indent
            name = re.match(r"[\"']?([\w.-]+)[\"']?\s*:", line.lstrip())
            if depth == indent and name:
                found.add(name[1])
    return found


def _docker(repo, folder, name, args):
    if name == "docker-compose" or args[:1] == ["compose"]:
        return _compose(repo, folder, args if name == "docker-compose" else args[1:])
    args = args[1:] if args[:1] == ["buildx"] else args
    if args[:1] == ["build"]:
        files = _option(args, "-f", "--file")
        if files:
            return _worst(repo.find(folder, file) for file in files)
        with_value = (
            "-t",
            "--tag",
            "--build-arg",
            "--target",
            "--platform",
            "--network",
            "--progress",
        )
        context = (_positional(args[1:], with_value) or ["."])[-1]
        verdict, why = repo.find(folder, context)
        if verdict != OK:
            return verdict, why
        return repo.find_any(
            _join(folder, context), ["Dockerfile", "Containerfile"], "Dockerfile"
        )
    return UNKNOWN, "it is not part of the repository"


_INLINE_COMMANDS = (
    PACKAGE_MANAGERS
    | RUNNERS
    | SERVERS
    | {
        "npx",
        "bunx",
        "python",
        "python3",
        "pip",
        "pip3",
        "make",
        "docker",
        "docker-compose",
        "bash",
        "sh",
        "node",
    }
)


def _is_known_command(words):
    words = words[1:] if words[:1] == ["$"] else words
    return (
        len(words) > 1
        and words[0] in _INLINE_COMMANDS
        and not _VERSION.fullmatch(words[1])
    )


def _shown(words):
    """The command for a message, without the values that can be secrets."""
    shown, hide = [], False
    for word in words:
        name, equals, _ = word.partition("=")
        if hide:
            word = _PLACEHOLDER
        elif equals and re.fullmatch(r"[\w-]+", name):
            word = name + "=" + _PLACEHOLDER
        elif words[0] in ("mysql", "mysqldump", "mariadb") and re.match(r"-p.", word):
            word = "-p" + _PLACEHOLDER
        hide = not hide and bool(_SENSITIVE.fullmatch(word))
        shown.append(without_credentials(word))
    return "`" + _short(" ".join(shown).replace("`", "'")) + "`"


def _short(text):
    text = without_credentials(" ".join(text.split()))
    return text if len(text) <= 80 else text[:79] + _PLACEHOLDER
