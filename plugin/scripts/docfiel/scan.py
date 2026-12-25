"""`run.py scan`: collect the facts of a repository, without a model.

The JSON document has two lists of the contract, `facts` and `findings`. The findings say what
was left out and which files hold secrets (check "secrets"), never the secret itself.
"""

import argparse
import json
import sys
from pathlib import Path

import docfiel.detectors
from docfiel.files import NotARepository, has_code, product_files
from docfiel.model import Fact, Finding, dumps
from docfiel.registry import discover
from docfiel.secrets import find_secrets


class DetectorError(Exception):
    """A detector broke its side of the contract."""


class NoProductCode(Exception):
    """The branch has nothing to document yet."""


def scan(root):
    """Return the facts and the findings of the repository at `root`."""
    listing = product_files(root)
    if not has_code(listing.files):
        raise NoProductCode
    secrets = [
        (path.as_posix(), secret)
        for path in listing.files
        for secret in find_secrets(path.as_posix(), _read(root / path))
    ]
    findings = listing.findings + [
        Finding(
            "secrets",
            "warning",
            file,
            secret.line,
            f"Possible secret in the code: {secret.kind}.",
            "exists",
        )
        for file, secret in secrets
    ]
    values = {secret.value for _, secret in secrets}
    return _facts(root, listing.files, values), findings


def main(argv):
    parser = argparse.ArgumentParser(
        prog="run.py scan", description="Collect the facts of a repository."
    )
    parser.add_argument(
        "--root", type=Path, default=Path("."), help="repository to scan"
    )
    parser.add_argument(
        "--out", type=Path, help="file for the JSON document (default: standard output)"
    )
    options = parser.parse_args(argv)
    try:
        facts, findings = scan(options.root)
    except NotARepository as error:
        print(
            f"docfiel: {error}. Run the scan inside a Git repository.", file=sys.stderr
        )
        return 2
    except NoProductCode:
        print(
            "docfiel: this branch has no product code, so there is nothing to document. "
            "Switch to the branch that has it and run the scan again.",
            file=sys.stderr,
        )
        return 1
    document = json.loads(dumps(Fact, facts)) | json.loads(dumps(Finding, findings))
    text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    if options.out:
        options.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


def _facts(root, files, secret_values):
    """The facts of every detector, each id once and none with a secret in its value."""
    allowed = {path.as_posix() for path in files}
    facts = {}
    for detector in discover(docfiel.detectors):
        for fact in detector.detect(root, list(files)):
            if fact.file not in allowed:
                raise DetectorError(
                    f"{detector.__name__} reported {fact.file}, which it did not receive"
                )
            if not _has_secret(fact, secret_values):
                facts.setdefault(fact.id, fact)
    return list(facts.values())


def _has_secret(fact, secret_values):
    value = fact.value or ""
    return any(secret in value for secret in secret_values) or bool(
        find_secrets(fact.file, value)
    )


def _read(path):
    """The text of a file, or nothing when it is binary."""
    content = path.read_bytes()
    return "" if b"\0" in content else content.decode("utf-8", "replace")
