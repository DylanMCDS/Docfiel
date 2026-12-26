import json
import signal
import subprocess
import sys
from pathlib import Path

import docfiel.checks
import pytest
from docfiel import sections, verify, workspace
from docfiel.model import Fact, Finding, Section, dumps, loads

FACTS = [
    Fact("script", "dev", "package.json", 2),
    Fact("package_manager", "npm", "package-lock.json", 1),
]
FAKE_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "shop"
    root.mkdir()
    (root / "package.json").write_text('{"scripts": {\n"dev": "vite"}}\n')
    (root / "package-lock.json").write_text("{}\n")
    (root / "README.md").write_text("# Shop\n\n```bash\nnpm run dev\n```\n")
    (tmp_path / "scan.json").write_text(dumps(Fact, FACTS))
    return root


def run(capsys, module, *args):
    """Run a command as the skill does: (exit code, JSON of its output or None, errors)."""
    code = module.main([str(arg) for arg in args])
    captured = capsys.readouterr()
    return code, json.loads(captured.out) if captured.out.strip() else None, captured.err


def check(capsys, repo, *args, docs=("README.md",)):
    out = repo.parent / "findings.json"
    scan = repo.parent / "scan.json"
    code, summary, errors = run(
        capsys, verify, "--root", repo, "--scan", scan, "--out", out, *args, *docs
    )
    return code, summary, errors


def findings(repo):
    return loads(Finding, (repo.parent / "findings.json").read_text())


def break_readme(repo):
    (repo / "README.md").write_text("```bash\nnpm run missing\n```\n")


def test_verify_exits_1_only_with_errors(repo, capsys):
    code, summary, _ = check(capsys, repo)
    assert (code, summary["errors"]) == (0, 0)
    assert {f.severity for f in findings(repo)} == {"ok"}

    (repo / "README.md").write_text("[site](https://example.com)\n")
    code, summary, _ = check(capsys, repo)
    assert (code, summary["errors"]) == (0, 0)
    assert {f.level for f in findings(repo)} == {"unverifiable"}

    break_readme(repo)
    code, summary, _ = check(capsys, repo)
    assert (code, summary["errors"]) == (1, 1)
    assert [(f.file, f.line) for f in findings(repo) if f.severity == "error"] == [("README.md", 2)]


def test_verify_runs_every_check(repo, capsys, tmp_path, monkeypatch):
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "zz_new.py").write_text(
        "from docfiel.model import Finding\n"
        "def check(root, docs, facts):\n"
        "    assert facts\n"
        "    yield Finding('zz_new', 'error', docs[0].as_posix(), 1, 'seen', 'exists')\n"
    )
    monkeypatch.setattr(docfiel.checks, "__path__", [*docfiel.checks.__path__, str(extra)])

    code, _, _ = check(capsys, repo)

    assert code == 1
    assert {"claims", "zz_new"} <= {f.check for f in findings(repo)}


def test_a_check_that_fails_is_not_a_result(repo, capsys, tmp_path, monkeypatch):
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "zz_bad.py").write_text("def check(root, docs, facts):\n    raise KeyError('x')\n")
    monkeypatch.setattr(docfiel.checks, "__path__", [str(extra)])

    code, summary, errors = check(capsys, repo)

    assert (code, summary) == (2, None)
    assert "zz_bad" in errors
    assert not (repo.parent / "findings.json").exists()


def test_broken_markers_are_an_error(repo, capsys):
    (repo / "README.md").write_text("# Shop\n<!-- docfiel:begin install -->\ntext\n")

    code, _, _ = check(capsys, repo)

    assert code == 1
    assert [f.check for f in findings(repo) if f.severity == "error"] == ["sections"]


@pytest.mark.parametrize("doc", ["../outside.md", "/etc/hosts", "missing.md"])
def test_verify_reads_only_documents_of_the_repository(repo, capsys, doc):
    (repo.parent / "outside.md").write_text("# Outside\n")

    code, summary, errors = check(capsys, repo, docs=[doc])

    assert (code, summary) == (2, None)
    assert doc in errors


def test_counts_the_corrections_and_says_when_to_stop(repo, capsys):
    attempts = repo.parent / "attempts.json"
    break_readme(repo)

    results = [check(capsys, repo, "--attempts", attempts) for _ in range(4)]

    assert [code for code, _, _ in results] == [1, 1, 1, 1]
    assert [summary["corrections"] for _, summary, _ in results] == [0, 1, 2, 3]
    assert [summary["next"] for _, summary, _ in results] == ["correct"] * 3 + ["stop"]

    before = (repo.parent / "findings.json").read_text()
    code, summary, errors = check(capsys, repo, "--attempts", attempts)
    assert (code, summary) == (2, None)
    assert "3 corrections" in errors
    assert (repo.parent / "findings.json").read_text() == before
    # Without the counter it is the last check of what will be delivered.
    assert check(capsys, repo)[0] == 1


def test_stops_as_soon_as_there_are_no_errors(repo, capsys):
    attempts = repo.parent / "attempts.json"
    break_readme(repo)
    check(capsys, repo, "--attempts", attempts)
    (repo / "README.md").write_text("```bash\nnpm run dev\n```\n")

    code, summary, _ = check(capsys, repo, "--attempts", attempts)

    assert (code, summary["corrections"], summary["next"]) == (0, 1, "report")


def test_checking_again_without_errors_is_not_a_correction(repo, capsys):
    attempts = repo.parent / "attempts.json"

    clean = [check(capsys, repo, "--attempts", attempts) for _ in range(6)]

    assert [code for code, _, _ in clean] == [0] * 6
    assert [summary["corrections"] for _, summary, _ in clean] == [0] * 6

    # An error that appears later still has its three corrections, and only those.
    break_readme(repo)
    failing = [check(capsys, repo, "--attempts", attempts) for _ in range(5)]
    assert [code for code, _, _ in failing] == [1, 1, 1, 1, 2]
    assert [summary["corrections"] for _, summary, _ in failing[:4]] == [0, 1, 2, 3]


def test_checks_without_errors_do_not_give_more_corrections(repo, capsys):
    attempts = repo.parent / "attempts.json"
    for _ in range(3):
        break_readme(repo)
        assert check(capsys, repo, "--attempts", attempts)[0] == 1
        (repo / "README.md").write_text("```bash\nnpm run dev\n```\n")
        assert check(capsys, repo, "--attempts", attempts)[0] == 0

    assert check(capsys, repo, "--attempts", attempts)[1]["corrections"] == 3
    break_readme(repo)
    assert check(capsys, repo, "--attempts", attempts)[1]["next"] == "stop"
    assert check(capsys, repo, "--attempts", attempts)[0] == 2


def test_a_damaged_counter_does_not_start_again(repo, capsys):
    attempts = repo.parent / "attempts.json"
    attempts.write_text("oops")

    code, summary, errors = check(capsys, repo, "--attempts", attempts)

    assert (code, summary) == (2, None)
    assert "attempts.json" in errors


def test_a_section_that_nobody_recorded_is_an_error(repo, capsys):
    (repo / "README.md").write_text(README)

    code, _, _ = check(capsys, repo)

    assert code == 1
    (error,) = [f for f in findings(repo) if f.severity == "error"]
    assert (error.check, error.file) == ("sections", "README.md")
    assert "install" in error.message


def test_a_section_changed_after_its_record_is_a_warning(committed, capsys):
    (committed / "README.md").write_text(README)
    record(capsys, committed, INSTALL)
    assert check(capsys, committed)[1]["warnings"] == 0
    (committed / "README.md").write_text(README.replace("npm run dev", "npm run dev "))

    code, summary, _ = check(capsys, committed)

    assert (code, summary["warnings"]) == (0, 1)
    assert [f.check for f in findings(committed) if f.severity == "warning"] == ["sections"]


def test_hides_the_secrets_again_when_it_is_stopped(committed, capsys, tmp_path, monkeypatch):
    (committed / "settings.py").write_text(f'TOKEN = "{FAKE_TOKEN}"\n')
    save(committed)
    space = Path(run(capsys, workspace, "create", "--root", committed)[1]["path"])
    found = [Finding("secrets", "warning", "settings.py", 1, "x", "exists")]
    (tmp_path / "secrets.json").write_text(dumps(Finding, found))
    run(capsys, workspace, "hide", "--root", space, "--scan", tmp_path / "secrets.json")
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "zz_stop.py").write_text(
        "import os, signal\n"
        "def check(root, docs, facts):\n"
        "    assert (root / 'settings.py').exists()\n"
        "    os.kill(os.getpid(), signal.SIGTERM)\n"
    )
    monkeypatch.setattr(docfiel.checks, "__path__", [str(extra)])
    previous = signal.signal(signal.SIGTERM, lambda *_: None)
    try:
        with pytest.raises(SystemExit) as stopped:
            check(capsys, space)
    finally:
        signal.signal(signal.SIGTERM, previous)

    assert stopped.value.code == 2
    assert not (space / "settings.py").exists()
    assert run(capsys, workspace, "restore", "--root", space)[1] == {"restored": ["settings.py"]}


# sections

README = """# Shop

By hand.

<!-- docfiel:begin install -->
```bash
npm run dev
```
<!-- docfiel:end install -->
"""


@pytest.fixture
def committed(repo, monkeypatch):
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Ana")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "ana@example.com")
    git(repo, "init", "-q")
    save(repo)
    return repo


def git(folder, *args):
    subprocess.run(["git", "-C", str(folder), *args], check=True, capture_output=True)


def save(repo):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "x")


def record(capsys, repo, uses):
    path = repo.parent / "uses.json"
    path.write_text(json.dumps(uses))
    scan = repo.parent / "scan.json"
    return run(capsys, sections, "record", "--root", repo, "--scan", scan, "--uses", path)


def manifest(repo):
    return loads(Section, (repo / ".docfiel" / "manifest.json").read_text())


INSTALL = {"README.md": {"install": [fact.id for fact in FACTS]}}


def test_sections_are_written_with_their_facts(committed, capsys):
    (committed / "README.md").write_text(README)

    code, result, _ = record(capsys, committed, INSTALL)

    assert (code, result) == (0, {"recorded": {"README.md": ["install"]}})
    (section,) = manifest(committed)
    assert section.facts == {fact.id: fact.hash for fact in FACTS}
    assert (committed / "README.md").read_text() == README


@pytest.mark.parametrize(
    ("uses", "reason"),
    [
        ({"README.md": {"install": ["script:package.json:invented"]}}, "invented"),
        ({"README.md": {"other": []}}, "other"),
        ({"README.md": {}}, "install"),
        ({"../README.md": {"install": []}}, "outside"),
        ({"README.md": ["install"]}, "uses.json"),
        ([], "uses.json"),
    ],
)
def test_does_not_record_what_it_cannot_prove(committed, capsys, uses, reason):
    (committed / "README.md").write_text(README)

    code, result, errors = record(capsys, committed, uses)

    assert (code, result) == (2, None)
    assert reason in errors
    assert not (committed / ".docfiel" / "manifest.json").exists()


def test_does_not_lose_a_section_edited_by_hand(committed, capsys):
    readme = committed / "README.md"
    readme.write_text(README)
    record(capsys, committed, INSTALL)
    readme.write_text(README.replace("npm run dev", "npm run dev # by hand"))
    save(committed)

    assert run(capsys, sections, "status", "--root", committed)[1] == {
        "language": None,
        "sections": {"README.md": {"install": "edited"}},
    }
    readme.write_text(README.replace("npm run dev", "npm start"))
    before = manifest(committed)
    code, _, errors = record(capsys, committed, INSTALL)

    assert code == 2
    assert "edited by hand" in errors
    assert manifest(committed) == before


def test_a_correction_of_an_own_section_can_be_recorded(committed, capsys):
    readme = committed / "README.md"
    readme.write_text(README)
    record(capsys, committed, INSTALL)
    save(committed)
    readme.write_text(README.replace("npm run dev", "npm run dev -- --host"))

    code, _, _ = record(capsys, committed, INSTALL)

    assert code == 0
    assert run(capsys, sections, "status", "--root", committed)[1]["sections"] == {
        "README.md": {"install": "intact"}
    }


def test_remembers_the_language_of_the_repository(committed, capsys):
    assert run(capsys, sections, "status", "--root", committed)[1]["language"] is None

    assert run(capsys, sections, "language", "--root", committed, "es")[0] == 0

    assert run(capsys, sections, "status", "--root", committed)[1]["language"] == "es"
    config = committed / ".docfiel" / "config.json"
    assert json.loads(config.read_text()) == {"schema_version": 1, "language": "es"}


def test_changing_the_language_keeps_the_rest_of_the_configuration(committed, capsys):
    config = committed / ".docfiel" / "config.json"
    config.parent.mkdir()
    config.write_text('{"schema_version": 1, "language": "es", "exclude": ["old/"]}')

    run(capsys, sections, "language", "--root", committed, "en")

    assert json.loads(config.read_text())["exclude"] == ["old/"]
    config.write_text('{"schema_version": 99, "language": "es"}')
    code, _, errors = run(capsys, sections, "language", "--root", committed, "en")
    assert code == 2
    assert "schema_version" in errors
    assert "99" in config.read_text()


def test_the_language_is_not_written_through_a_link(committed, capsys, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    Path(committed / ".docfiel").symlink_to(outside)

    code, _, _ = run(capsys, sections, "language", "--root", committed, "es")

    assert code == 2
    assert list(outside.iterdir()) == []


def test_the_error_of_a_check_does_not_show_what_it_was_reading(repo, capsys, tmp_path, monkeypatch):
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "zz_decode.py").write_text(
        f"def check(root, docs, facts):\n    (b'{FAKE_TOKEN}' + bytes([255])).decode()\n"
    )
    monkeypatch.setattr(docfiel.checks, "__path__", [str(extra)])

    code, _, errors = check(capsys, repo)

    assert code == 2
    assert "UnicodeDecodeError" in errors
    assert FAKE_TOKEN not in errors


def test_an_old_document_that_is_not_utf8_can_be_replaced(committed, capsys):
    readme = committed / "README.md"
    readme.write_text(README)
    record(capsys, committed, INSTALL)
    readme.write_bytes(README.replace("By hand", "A mano, señor").encode("latin-1"))
    save(committed)
    readme.write_text(README)

    assert record(capsys, committed, INSTALL)[0] == 0


@pytest.mark.parametrize("name", ["manifest.json", "config.json"])
def test_reads_nothing_through_a_link_that_leaves_the_repository(committed, capsys, tmp_path, name):
    (tmp_path / "outside.json").write_text('{"schema_version": 1, "sections": [], "language": "es"}')
    folder = committed / ".docfiel"
    folder.mkdir()
    (folder / name).symlink_to(tmp_path / "outside.json")

    code, result, _ = run(capsys, sections, "status", "--root", committed)

    assert (code, result) == (2, None)


@pytest.mark.parametrize("name", ["SIGKILL", "SIGHUP", "SIGTERM"])
def test_the_next_check_hides_what_a_killed_one_left(committed, capsys, tmp_path, name):
    (committed / "settings.py").write_text(f'TOKEN = "{FAKE_TOKEN}"\n')
    save(committed)
    space = Path(run(capsys, workspace, "create", "--root", committed)[1]["path"])
    found = [Finding("secrets", "warning", "settings.py", 1, "x", "exists")]
    (tmp_path / "secrets.json").write_text(dumps(Finding, found))
    run(capsys, workspace, "hide", "--root", space, "--scan", tmp_path / "secrets.json")
    extra = tmp_path / "extra"
    extra.mkdir()
    (extra / "zz_killed.py").write_text(
        "import os, signal\n"
        "def check(root, docs, facts):\n"
        "    assert (root / 'settings.py').exists()\n"
        f"    os.kill(os.getpid(), signal.{name})\n"
    )
    program = (
        "import sys; sys.path.insert(0, sys.argv[1])\n"
        "import docfiel.checks; from docfiel import verify\n"
        "docfiel.checks.__path__ = [sys.argv[2]]\n"
        "sys.exit(verify.main(sys.argv[3:]))\n"
    )
    scripts = Path(verify.__file__).parent.parent
    scan, out = committed.parent / "scan.json", committed.parent / "findings.json"
    arguments = ["--root", space, "--scan", scan, "--out", out, "README.md"]
    killed = subprocess.run(
        [sys.executable, "-c", program, scripts, extra, *arguments],
        check=False,
        capture_output=True,
    )
    assert killed.returncode != 0

    # Even when the next check cannot be done.
    assert check(capsys, space, docs=["missing.md"])[0] == 2
    assert not (space / "settings.py").exists()
    assert check(capsys, space)[0] == 0
    assert not (space / "settings.py").exists()
    assert run(capsys, workspace, "restore", "--root", space)[1] == {"restored": ["settings.py"]}
