import importlib.util
import socket
from pathlib import Path
from types import SimpleNamespace

import docfiel.checks
import pytest
from docfiel.model import Finding
from docfiel.registry import discover

EVALS = Path(__file__).parent.parent / "evals"


@pytest.fixture
def evals():
    # Loaded by its path: "run" is also the name of the entry point of the plugin.
    spec = importlib.util.spec_from_file_location("docfiel_evals", EVALS / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def changed(change):
    """The real checks, with the findings that `change` returns for each document set."""

    def check(root, docs, facts):
        found = [f for module in discover(docfiel.checks) for f in module.check(root, docs, facts)]
        return change(found)

    return [SimpleNamespace(check=check)]


def test_fails_when_detection_drops_below_the_threshold(evals, capsys):
    without_links = changed(lambda found: [f for f in found if "link" not in f.message.lower()])

    assert evals.main(["--offline"], checks=without_links) == 1
    output = capsys.readouterr().out
    assert "links: 0 of 10" in output
    assert "False positives: 0" in output


def test_fails_on_a_false_positive(evals, capsys):
    invented = Finding("claims", "error", "README.md", 1, "invented", "exists")

    assert evals.main(["--offline"], checks=changed(lambda found: [*found, invented])) == 1
    output = capsys.readouterr().out
    assert "README.md:1: invented" in output
    assert "False positives: 3" in output


def test_the_checks_of_the_plugin_pass(evals, capsys):
    assert evals.main(["--offline"]) == 0, capsys.readouterr().out


def test_a_case_that_changes_nothing_is_refused(evals, monkeypatch, capsys):
    monkeypatch.setattr(evals.json, "loads", lambda _: [
        {"repo": "booking", "file": "README.md", "find": "not there", "put": "x", "why": ""}
    ] * 10)

    assert evals.main(["--offline"], checks=[]) == 2
    assert "must appear once" in capsys.readouterr().err


def test_a_check_cannot_use_the_network(evals):
    def check(root, docs, facts):
        with socket.socket() as connection:
            connection.connect(("127.0.0.1", 9))

    with pytest.raises(OSError, match="must not use the network"):
        evals.main(["--offline"], checks=[SimpleNamespace(check=check)])
