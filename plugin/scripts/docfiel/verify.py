"""`run.py verify`: check the documents against the facts, without a model.

Runs every module of `docfiel/checks/` and the check of the section markers. With `--attempts` it
also counts the corrections, so the limit does not depend on who corrects remembering it.
"""

import argparse
import json
import signal
import sys
from contextlib import contextmanager
from pathlib import Path

import docfiel.checks
from docfiel import sections, workspace
from docfiel.model import (
    ContractError,
    Fact,
    Finding,
    content_hash,
    dumps,
    exit_code,
    loads,
)
from docfiel.registry import discover
from docfiel.report import MAX_ATTEMPTS


class VerifyError(Exception):
    """The check could not be done, which is not the same as finding errors."""


def verify(root, docs, facts):
    """The findings of every check on `docs`, paths relative to `root`."""
    findings = _section_findings(root, docs)
    with _hidden_files_present(root):
        for module in discover(docfiel.checks):
            try:
                findings += module.check(root, list(docs), list(facts))
            except Exception as error:
                # Only the type: the message may quote the file it was reading, secrets included.
                name, kind = module.__name__.rpartition(".")[2], type(error).__name__
                raise VerifyError(f"the check {name} failed with {kind}") from error
    return findings


def _section_findings(root, docs):
    """Each section needs its record: without one, nobody knows which facts it came from."""
    recorded = {(s.file, s.id): s.content_hash for s in sections._saved(root)}
    findings = []
    for doc in docs:
        file = doc.as_posix()
        text = (root / doc).read_text(encoding="utf-8", errors="replace")
        try:
            blocks = sections.parse(text, file)
        except sections.SectionError as error:
            findings.append(Finding("sections", "error", file, None, str(error), "exists"))
            continue
        for block in blocks:
            digest = recorded.get((file, block.id))
            if digest == content_hash(block.content):
                continue
            severity, problem = (
                ("error", "is not in the manifest: record it with its facts")
                if digest is None
                else ("warning", "changed after it was recorded")
            )
            line = text.count("\n", 0, block.start)
            message = f"section '{block.id}' {problem}"
            findings.append(Finding("sections", severity, file, line, message, "exists"))
    return findings


@contextmanager
def _hidden_files_present(root):
    """Put back the files hidden because of their secrets: a document may name them.

    Their list stays on disk until they are hidden again, because a killed process runs nothing
    else. `_hide_again` is the first thing that the next check does.
    """
    if not _is_workspace(root):
        yield
        return
    hidden = json.loads(workspace._state_file(root).read_text(encoding="utf-8"))["hidden"]
    # By default these signals end Python without running the "finally".
    names = [name for name in ("SIGTERM", "SIGHUP") if hasattr(signal, name)]
    previous = {getattr(signal, name): signal.getsignal(getattr(signal, name)) for name in names}
    try:
        for number in previous:
            signal.signal(number, lambda *_: sys.exit(2))
        if hidden:
            _pending_file(root).write_text(json.dumps(hidden), encoding="utf-8")
            workspace.restore(root)
        yield
    finally:
        for number in previous:
            signal.signal(number, signal.SIG_IGN)
        try:
            _hide_again(root)
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler)


def _pending_file(root):
    """The files that a check has put back, in the Git folder of the worktree."""
    return workspace._state_file(root).with_name("docfiel-verify.json")


def _hide_again(root):
    if not _is_workspace(root) or not _pending_file(root).exists():
        return
    files = json.loads(_pending_file(root).read_text(encoding="utf-8"))
    workspace.hide(root, [Finding("secrets", "warning", f, 1, "Hidden.", "exists") for f in files])
    _pending_file(root).unlink()


def _is_workspace(root):
    try:
        return workspace._state_file(root).exists()
    except workspace.WorkspaceError:
        return False


def _documents(root, names):
    docs = []
    for name in names:
        path = workspace.inside(root, name)
        if not path.is_file():
            raise VerifyError(f"{name} is not a file of the repository")
        docs.append(path.relative_to(root.resolve()))
    return list(dict.fromkeys(docs))


def _corrections(path):
    """How many corrections there are with this check: one for each check that found errors before.

    A damaged counter is an error: it must not start again.
    """
    if not path.exists():
        return 0
    try:
        counter = json.loads(path.read_text(encoding="utf-8"))
        done, failed = counter["corrections"], counter["failed"]
        if type(done) is int and done >= 0 and type(failed) is bool:
            return done + failed
    except (ValueError, KeyError, TypeError):
        pass
    raise VerifyError(f"{path} is not a counter of corrections")


def main(argv):
    parser = argparse.ArgumentParser(
        prog="run.py verify", description="Check the documents against the facts."
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="repository or worktree")
    parser.add_argument("--scan", type=Path, required=True, help="JSON document of the scan")
    parser.add_argument("--out", type=Path, required=True, help="file for the JSON of the findings")
    parser.add_argument(
        "--attempts",
        type=Path,
        help=f"counter of corrections: only {MAX_ATTEMPTS} checks are done after one with errors",
    )
    parser.add_argument("docs", nargs="+", help="documents, relative to the root")
    options = parser.parse_args(argv)
    try:
        _hide_again(options.root)
        corrections = _corrections(options.attempts) if options.attempts else None
        if corrections is not None and corrections > MAX_ATTEMPTS:
            raise VerifyError(
                f"the {MAX_ATTEMPTS} corrections were already used: what still fails is pending"
            )
        docs = _documents(options.root, options.docs)
        facts = loads(Fact, options.scan.read_text(encoding="utf-8"))
        findings = verify(options.root, docs, facts)
        options.out.write_text(dumps(Finding, findings), encoding="utf-8")
        if options.attempts:
            counter = json.dumps(
                {"corrections": corrections, "failed": bool(exit_code(findings))}
            )
            options.attempts.write_text(counter, encoding="utf-8")
    except (
        VerifyError,
        sections.SectionError,
        workspace.WorkspaceError,
        ContractError,
        OSError,
        ValueError,  # damaged state
    ) as error:
        print(f"docfiel: {error}", file=sys.stderr)
        return 2
    code = exit_code(findings)
    summary = {
        "errors": sum(f.severity == "error" for f in findings),
        "warnings": sum(f.severity == "warning" for f in findings),
    }
    if corrections is not None:
        summary["corrections"] = corrections
        summary["next"] = (
            "report" if not code else "correct" if corrections < MAX_ATTEMPTS else "stop"
        )
    print(json.dumps(summary, indent=2))
    return code
