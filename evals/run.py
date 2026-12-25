"""Measures the checks of Docfiel: `python evals/run.py --offline`.

`repos/` has small projects whose documents are correct. Each entry of `cases/TYPE.json` puts one
error in one file: `find` (which must appear once) becomes `put`. The checks must report every
seeded error where it is, and nothing in the correct documents. No model is used.

Exit codes: 0 passed, 1 below the threshold or a false positive, 2 the cases are wrong.
"""

import argparse
import json
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugin" / "scripts"))

import docfiel.checks
from docfiel.registry import discover
from docfiel.scan import scan

THRESHOLD = 0.95
MIN_CASES, MIN_DOCUMENTS = 40, 10


class CaseError(Exception):
    """A case does not say what it seems to say, so its result would mean nothing."""


class Repo:
    """A copy of a sample project, inside Git as the scan needs."""

    def __init__(self, source, folder, checks):
        self.root = folder / source.name
        shutil.copytree(source, self.root)
        for command in (["init", "-q"], ["add", "-A", "-f"]):
            subprocess.run(["git", "-C", self.root, *command], check=True)
        self.docs = sorted(p.relative_to(self.root) for p in self.root.rglob("*.md"))
        self.checks = checks
        # The errors are only in documents and images, so the facts are the same in every case.
        self.facts, _ = scan(self.root)

    def errors(self):
        return [
            finding
            for check in self.checks
            for finding in check.check(self.root, self.docs, self.facts)
            if finding.severity == "error"
        ]

    def detects(self, case):
        """Whether the checks report the error of `case` in its file and in its line."""
        path = self.root / case["file"]
        before = path.read_bytes()
        text = before.decode("utf-8")
        if text.count(case["find"]) != 1 or case["find"] == case["put"]:
            raise CaseError(f"{case['repo']}/{case['file']}: {case['find']!r} must appear once")
        path.write_bytes(text.replace(case["find"], case["put"]).encode("utf-8"))
        try:
            found = [e for e in self.errors() if e.file == case["file"]]
        finally:
            path.write_bytes(before)
        # What was removed has no line, and the problem of an image may be the whole file.
        if not case["put"] or path.suffix != ".md":
            return bool(found)
        first = text[: text.index(case["find"])].count("\n") + 1
        last = first + case["put"].rstrip("\n").count("\n")
        return any(first <= error.line <= last for error in found)


def main(argv, checks=None):
    parser = argparse.ArgumentParser(description="Measure the checks with seeded errors.")
    parser.add_argument("--offline", action="store_true", help="fail if anything uses the network")
    options = parser.parse_args(argv)
    checks = discover(docfiel.checks) if checks is None else checks
    connect, lookup = socket.socket.connect, socket.getaddrinfo
    if options.offline:
        socket.socket.connect = socket.getaddrinfo = _refuse
    try:
        with tempfile.TemporaryDirectory(prefix="docfiel-evals-") as folder:
            return measure(Path(folder), checks)
    except CaseError as error:
        print(f"evals: {error}", file=sys.stderr)
        return 2
    finally:
        socket.socket.connect, socket.getaddrinfo = connect, lookup


def measure(folder, checks):
    cases = {p.stem: json.loads(p.read_text("utf-8")) for p in sorted(HERE.glob("cases/*.json"))}
    repos = {p.name: Repo(p, folder, checks) for p in sorted(HERE.glob("repos/*"))}
    total = sum(map(len, cases.values()))
    documents = sum(len(repo.docs) for repo in repos.values())
    if total < MIN_CASES or documents < MIN_DOCUMENTS:
        raise CaseError(f"{total} errors and {documents} documents are too few")

    false_positives = [(name, error) for name, repo in repos.items() for error in repo.errors()]
    missed = []
    for kind, listed in cases.items():
        lost = [case for case in listed if not repos[case["repo"]].detects(case)]
        missed += [(kind, case) for case in lost]
        print(f"{kind}: {len(listed) - len(lost)} of {len(listed)}")
    detected = (total - len(missed)) / total
    print(f"Detected: {total - len(missed)} of {total} ({detected:.1%}, minimum {THRESHOLD:.0%})")
    print(f"False positives: {len(false_positives)} in {documents} correct documents")
    for kind, case in missed:
        print(f"  missed {kind}: {case['repo']}/{case['file']}: {case['put']!r}, {case['why']}")
    for name, error in false_positives:
        print(f"  false positive: {name}/{error.file}:{error.line}: {error.message}")
    return int(detected < THRESHOLD or bool(false_positives))


def _refuse(*_, **__):
    raise OSError("the evaluation must not use the network")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
