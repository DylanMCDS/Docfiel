"""`run.py workspace`: a clean worktree where the documents are written, in a branch of its own.

create   a worktree of the last commit, next to the repository
hide     take out of it the files with secrets that the scan found
restore  put them back
commit   commit the documents that are named, and nothing else
remove   delete the worktree and keep the branch

Nothing here pushes, touches the current branch or runs the hooks of the repository.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path, PurePosixPath

from docfiel.model import CONFIDENCES, ContractError, Fact, Finding, Section, loads
from docfiel.secrets import find_secrets, is_secret_file

BRANCH = "docfiel-docs"
MANIFEST = ".docfiel/manifest.json"  # the one of sections.py, which imports this module
STATE = "docfiel-workspace.json"  # in the Git folder of the worktree, never in a commit
# With them, Git would work on the repository of whoever called this program.
_REDIRECTS = {
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_PREFIX",
    "GIT_OBJECT_DIRECTORY",
    "GIT_NAMESPACE",
}


class WorkspaceError(Exception):
    """The operation was refused, and nothing was changed."""


def inside(root, name):
    """The full path of `name` in the worktree `root`, or WorkspaceError when it could leave it."""
    root = Path(root).resolve()
    parts = PurePosixPath(name).parts
    if not parts or PurePosixPath(name).is_absolute() or ".." in parts:
        raise WorkspaceError(f"{name} is not a path inside the worktree")
    if any(part.lower() == ".git" for part in parts):
        raise WorkspaceError(f"{name} belongs to Git")
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise WorkspaceError(f"{name} goes through a symbolic link")
    return path


def create(root):
    try:
        top = Path(_git(root, "rev-parse", "--show-toplevel"))
    except WorkspaceError as error:
        raise WorkspaceError(f"{root} is not in a Git repository") from error
    try:
        _git(top, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    except WorkspaceError as error:
        raise WorkspaceError(
            "the repository has no commit yet: make the first one"
        ) from error
    branches = set(
        _git(
            top, "for-each-ref", "--format=%(refname:short)", "refs/heads"
        ).splitlines()
    )
    number = 1
    while True:
        suffix = "" if number == 1 else f"-{number}"
        branch, path = BRANCH + suffix, top.parent / f"{top.name}-docfiel{suffix}"
        if branch not in branches and not path.exists() and not path.is_symlink():
            break
        number += 1
    _git(top, "worktree", "add", "--quiet", "-b", branch, str(path), "HEAD")
    _save(path, {"branch": branch, "hidden": []})
    changes = bool(_git(top, "status", "--porcelain"))
    return {"path": str(path), "branch": branch, "uncommitted_changes": changes}


def hide(root, scan):
    """Delete from the worktree the files with a finding of the check "secrets"."""
    state = _load(root)
    files = sorted({finding.file for finding in scan if finding.check == "secrets"})
    paths = [(name, inside(root, name)) for name in files]
    hidden = [name for name, path in paths if path.is_file()]
    # Only what a commit can give back is deleted.
    saved = _names(root, "ls-tree", "-r", "--name-only", "-z", "HEAD") - set(
        _changed(root)
    )
    for name in hidden:
        if name not in saved:
            raise WorkspaceError(
                f"{name} is not committed as it is now: it was not hidden"
            )
    state["hidden"] = sorted({*state["hidden"], *hidden})
    _save(root, state)
    for name in hidden:
        inside(root, name).unlink()
    return {"hidden": state["hidden"]}


def restore(root):
    state = _load(root)
    hidden = state["hidden"]
    present = [name for name in hidden if os.path.lexists(Path(root) / name)]
    if present:
        raise WorkspaceError(
            f"these hidden files were written again: {', '.join(present)}"
        )
    if hidden:
        _git(root, "checkout", "--quiet", "HEAD", "--", *hidden)
    _save(root, {**state, "hidden": []})
    return {"restored": hidden}


def commit(root, message, files):
    state = _load(root)
    if _git(root, "branch", "--show-current") != state["branch"]:
        raise WorkspaceError(
            f"the worktree is no longer in the branch {state['branch']}"
        )
    for name in files:
        path = inside(root, name)
        clean = PurePosixPath(name).as_posix()
        if clean in state["hidden"]:
            raise WorkspaceError(
                f"{name} was hidden because of its secrets: a person must edit it"
            )
        if is_secret_file(name):
            raise WorkspaceError(f"{name} is a file for secrets")
        if not path.is_file():
            raise WorkspaceError(f"{name} is not a file")
        text = path.read_text(encoding="utf-8", errors="replace")
        hashes = _fact_hashes(text) if clean == MANIFEST else set()
        for secret in find_secrets(name, text):
            if secret.value in hashes:
                continue
            raise WorkspaceError(
                f"{name}:{secret.line} has a possible secret ({secret.kind})"
            )
    ignored = _names(
        root,
        "ls-files",
        "--others",
        "--ignored",
        "--exclude-standard",
        "-z",
        "--",
        *files,
    )
    if ignored:
        raise WorkspaceError(
            f"the repository ignores {_listed(ignored)}: a person must decide"
        )
    try:
        _git(root, "add", "--", *files)
        staged = _names(root, "diff", "--cached", "--name-only", "-z")
        extra = staged - {PurePosixPath(name).as_posix() for name in files}
        if extra:
            raise WorkspaceError(
                f"other files are staged in the worktree: {_listed(extra)}"
            )
        if not staged:
            raise WorkspaceError("there are no changes to commit in those files")
        _git(root, "commit", "--quiet", "--message", message)
    except WorkspaceError:
        _git(root, "reset", "--quiet", "HEAD", "--", *files)
        raise
    return {"branch": state["branch"], "commit": _git(root, "rev-parse", "HEAD")}


def remove(root):
    state = _load(root)
    # Git would delete the ignored files without a warning.
    pending = set(_changed(root)) - set(state["hidden"])
    pending |= _names(
        root,
        "ls-files",
        "--others",
        "--ignored",
        "--exclude-standard",
        "--directory",
        "-z",
    )
    if pending:
        raise WorkspaceError(f"these files are not committed: {_listed(pending)}")
    restore(root)
    main = Path(_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    _git(main, "worktree", "remove", str(Path(root).resolve()))
    return {"branch": state["branch"], "removed": str(root)}


def main(argv):
    parser = argparse.ArgumentParser(
        prog="run.py workspace", description=__doc__.split("\n")[0]
    )
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("create", "hide", "restore", "commit", "remove"):
        action = actions.add_parser(name)
        action.add_argument(
            "--root", type=Path, default=Path("."), help="repository or worktree"
        )
        if name == "hide":
            action.add_argument(
                "--scan", type=Path, required=True, help="JSON document of the scan"
            )
        if name == "commit":
            action.add_argument("--message", required=True)
            action.add_argument(
                "files", nargs="+", help="documents, relative to the worktree"
            )
    options = parser.parse_args(argv)
    try:
        if options.action == "create":
            result = create(options.root)
        elif options.action == "hide":
            result = hide(
                options.root, loads(Finding, options.scan.read_text(encoding="utf-8"))
            )
        elif options.action == "commit":
            result = commit(options.root, options.message, options.files)
        else:
            result = {"restore": restore, "remove": remove}[options.action](
                options.root
            )
    except (WorkspaceError, ContractError, OSError, UnicodeDecodeError) as error:
        print(f"docfiel: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _fact_hashes(manifest):
    """The hashes of a manifest that really are the ones of their facts.

    Next to a fact such as WORKER_TOKEN, its hash looks like the value of a secret. Each one is
    calculated again from the id of its fact, so any other value there is still suspicious.
    """
    try:
        sections = loads(Section, manifest)
    except ContractError:
        return set()
    return {
        digest
        for section in sections
        for fact_id, digest in section.facts.items()
        if digest in _possible_hashes(fact_id)
    }


def _possible_hashes(fact_id):
    """The hashes of the facts with this id: a path or a value may have a colon too."""
    kind, _, rest = fact_id.partition(":")
    parts = rest.split(":")
    for cut in range(1, len(parts)):
        file, value = ":".join(parts[:cut]), ":".join(parts[cut:])
        for confidence in CONFIDENCES:
            try:
                yield Fact(kind, value or None, file, 1, confidence).hash
            except ContractError:
                continue


def _names(root, *args):
    """The names that a Git command lists with -z."""
    return set(_git(root, *args, strip=False).split("\0")) - {""}


def _listed(names):
    names = sorted(names)
    rest = f" and {len(names) - 10} more" if len(names) > 10 else ""
    return ", ".join(names[:10]) + rest


def _changed(root):
    """The files of the worktree that differ from the last commit, untracked ones included."""
    names, entries = (
        [],
        iter(
            _git(root, "status", "--porcelain", "-z", "-uall", strip=False).split("\0")
        ),
    )
    for entry in entries:
        if entry:
            names.append(entry[3:])
            if "R" in entry[:2] or "C" in entry[:2]:
                names.append(next(entries, ""))
    return names


def _state_file(root):
    return Path(_git(root, "rev-parse", "--path-format=absolute", "--git-path", STATE))


def _load(root):
    """The state that `create` left. Without it, this is a folder where someone works."""
    try:
        return json.loads(_state_file(root).read_text(encoding="utf-8"))
    except (OSError, ValueError, WorkspaceError) as error:
        raise WorkspaceError(
            f"{root} is not a worktree of Docfiel: make one with `run.py workspace create`"
        ) from error


def _save(root, state):
    _state_file(root).write_text(json.dumps(state), encoding="utf-8")


def _git(folder, *args, strip=True):
    """Run Git without the hooks, the programs or the pathspec magic that a repository could use."""
    command = [
        "git",
        "--literal-pathspecs",
        "-c",
        f"core.hooksPath={os.devnull}",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "advice.addIgnoredFile=false",
        "-C",
        str(folder),
        *args,
    ]
    environment = {
        key: value for key, value in os.environ.items() if key not in _REDIRECTS
    }
    environment["GIT_TERMINAL_PROMPT"] = "0"
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="surrogateescape",
            env=environment,
            stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError as error:
        raise WorkspaceError("Git is not installed") from error
    if done.returncode:
        reason = done.stderr.strip().split("\n")[-1] or f"exit code {done.returncode}"
        raise WorkspaceError(f"git {args[0]} failed: {reason}")
    return done.stdout.strip() if strip else done.stdout
