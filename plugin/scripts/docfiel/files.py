"""Which files of a repository belong to the product."""

import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from docfiel.model import Finding
from docfiel.secrets import is_secret_file

MAX_BYTES = 1_000_000

# Tools of whoever develops the project: the documents must not describe them.
TOOLING_FOLDERS = frozenset(
    [
        ".uak",
        ".claude",
        ".agents",
        ".codex",
        ".cursor",
        ".gemini",
        ".windsurf",
        ".aider",
        ".githooks",
        ".husky",
        ".vscode",
        ".idea",
        ".docfiel",
    ]
)
TOOLING_FILES = frozenset(
    [
        "AGENTS.md",
        "CLAUDE.md",
        "CLAUDE.local.md",
        "GEMINI.md",
        ".cursorrules",
        ".mcp.json",
    ]
)
GENERATED_FOLDERS = frozenset(
    [
        "node_modules",
        "bower_components",
        "vendor",
        "site-packages",
        ".venv",
        "venv",
        "__pycache__",
        "dist",
        "build",
        "target",
        "coverage",
        ".next",
        ".nuxt",
        ".svelte-kit",
        ".turbo",
        ".gradle",
        ".tox",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
    ]
)
CODE_SUFFIXES = frozenset(
    [
        ".py",
        ".ipynb",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".ts",
        ".tsx",
        ".mts",
        ".cts",
        ".vue",
        ".svelte",
        ".astro",
        ".html",
        ".css",
        ".scss",
        ".go",
        ".rs",
        ".java",
        ".kt",
        ".kts",
        ".scala",
        ".swift",
        ".m",
        ".c",
        ".h",
        ".cc",
        ".cpp",
        ".hpp",
        ".cs",
        ".fs",
        ".vb",
        ".rb",
        ".php",
        ".ex",
        ".exs",
        ".erl",
        ".clj",
        ".hs",
        ".ml",
        ".lua",
        ".r",
        ".jl",
        ".dart",
        ".sql",
        ".sh",
        ".bash",
        ".ps1",
        ".tf",
        ".sol",
        ".zig",
    ]
)

# What the contract does not accept in a path: bytes that are not UTF-8, backslashes and drive letters.
_ODD_NAME = re.compile(r"[\ud800-\udfff\\]|(?<=^[A-Za-z]):")


class NotARepository(Exception):
    """`root` is not inside a Git repository, or Git is not available."""


@dataclass(frozen=True)
class Listing:
    files: list[Path]  # relative to the root, sorted
    findings: list[Finding]  # what was left out and why


def product_files(root):
    """List the tracked files of the product, and report what was left out.

    Tooling folders are left out without a finding: they are never part of the product.
    """
    files, findings, generated = [], [], Counter()
    for name in _tracked(root):
        path = PurePosixPath(name)
        folder = _generated_folder(path)
        if folder:
            generated[folder] += 1
        elif _ODD_NAME.search(name):
            findings.append(
                _left_out(_ODD_NAME.sub("\ufffd", name), "its name is not portable")
            )
        elif is_secret_file(name):
            findings.append(
                Finding(
                    "secrets",
                    "warning",
                    name,
                    None,
                    "File meant for secrets: not read.",
                    "exists",
                )
            )
        elif (
            TOOLING_FOLDERS.intersection(path.parts[:-1]) or path.name in TOOLING_FILES
        ):
            continue
        elif not _is_inside(root, name):
            findings.append(_left_out(name, "it is a symbolic link"))
        elif not (root / name).is_file():
            continue  # a submodule, or a file deleted without committing
        elif (size := (root / name).stat().st_size) > MAX_BYTES:
            findings.append(
                _left_out(
                    name, f"its size is {size:,} bytes and the limit is {MAX_BYTES:,}"
                )
            )
        else:
            files.append(Path(name))
    findings += [
        _left_out(folder, f"dependencies or build output, {count} files")
        for folder, count in sorted(generated.items())
    ]
    return Listing(sorted(files, key=Path.as_posix), findings)


def has_code(files):
    return any(path.suffix.lower() in CODE_SUFFIXES for path in files)


def _tracked(root):
    # fsmonitor can name a program in the configuration of the repository: never run it.
    command = ["git", "-c", "core.fsmonitor=false", "-C", str(root), "ls-files", "-z"]
    try:
        result = subprocess.run(command, capture_output=True, check=False)
    except FileNotFoundError as error:
        raise NotARepository("Git is not installed") from error
    if result.returncode:
        raise NotARepository(f"{root} is not a readable Git repository")
    # During a merge conflict Git lists the same file several times.
    names = result.stdout.decode("utf-8", "surrogateescape").split("\0")
    return sorted(set(names) - {""})


def _generated_folder(path):
    for index, part in enumerate(path.parts[:-1]):
        if part in GENERATED_FOLDERS:
            return "/".join(path.parts[: index + 1])
    return None


def _is_inside(root, name):
    """True when neither the file nor a folder on its way is a symbolic link."""
    return (root / name).resolve() == root.resolve() / name


def _left_out(file, reason):
    return Finding("scan", "warning", file, None, f"Not analyzed: {reason}.", "exists")
