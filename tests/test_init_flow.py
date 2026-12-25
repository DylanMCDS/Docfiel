"""The commands of `/docfiel:init` in the order of its skill, on a repository made for the test."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SKILL = ROOT / "plugin" / "skills" / "init" / "SKILL.md"
COVERS = ROOT / "tests" / "fixtures" / "visuals"
# Built in pieces so that no secret scanner takes it for a real one.
FAKE_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"

README = """# Shop

Written by Ana, and it must stay.

The token is read in `settings.py`.

<!-- docfiel:begin install -->
## Installation

```bash
COMMAND
```
<!-- docfiel:end install -->
"""


def git(folder, *args):
    done = subprocess.run(
        ["git", "-C", str(folder), *args], check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Ana")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "ana@example.com")
    root = tmp_path / "shop"
    root.mkdir()
    git(tmp_path, "init", "-q", "-b", "main", str(root))
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "remote.git"))
    git(root, "remote", "add", "origin", str(tmp_path / "remote.git"))
    (root / "package.json").write_text('{\n  "name": "shop",\n  "scripts": { "dev": "vite" }\n}\n')
    (root / "package-lock.json").write_text("{}\n")
    (root / "main.js").write_text("console.log(process.env.SHOP_PORT);\n")
    (root / "settings.py").write_text(f'TOKEN = "{FAKE_TOKEN}"\n')
    (root / "README.md").write_text("# Shop\n\nWritten by Ana, and it must stay.\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "first")
    (root / "README.md").write_text("not saved yet\n")
    return root


class Flow:
    def __init__(self, run_cli, repo):
        self.cli, self.repo, self.temp = run_cli, repo, repo.parent / "temp"
        self.temp.mkdir()
        self.space = Path(self.json("workspace", "create", "--root", repo)["path"])
        self.scan, self.findings = self.temp / "scan.json", self.temp / "findings.json"
        assert self.run("scan", "--root", self.space, "--out", self.scan).returncode == 0
        self.json("workspace", "hide", "--root", self.space, "--scan", self.scan)

    def run(self, *args):
        return self.cli(*[str(arg) for arg in args])

    def json(self, *args):
        done = self.run(*args)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    def write(self, command):
        (self.space / "README.md").write_text(README.replace("COMMAND", command))
        uses = self.temp / "uses.json"
        uses.write_text(json.dumps({"README.md": {"install": ["script:package.json:dev"]}}))
        self.json(
            "sections", "record", "--root", self.space, "--scan", self.scan, "--uses", uses
        )

    def verify(self, *extra):
        return self.run(
            "verify", "--root", self.space, "--scan", self.scan, "--out", self.findings,
            *extra, "README.md",
        )  # fmt: skip

    def report(self, attempts):
        out = self.temp / "report.md"
        done = self.run(
            "report", "--findings", self.findings, "--scan", self.scan, "--language", "es",
            "--attempts", attempts, "--seconds", 65, "--out", out,
        )  # fmt: skip
        assert done.returncode == 0, done.stderr
        return out.read_text()


def test_the_scripts_chain_from_scan_to_report(run_cli, repo):
    head, status = git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain")
    flow = Flow(run_cli, repo)
    attempts = flow.temp / "attempts.json"
    assert not (flow.space / "settings.py").exists()

    flow.json("sections", "language", "--root", flow.space, "es")
    flow.write("npm run develop")
    shutil.copy(COVERS / "cover-dark.svg", flow.space)
    assert flow.verify("--attempts", attempts).returncode == 1
    flow.write("npm run dev")
    second = flow.verify("--attempts", attempts)
    assert second.returncode == 0, second.stdout + flow.findings.read_text()
    assert json.loads(second.stdout)["corrections"] == 1
    # The file with a secret exists for the check, and it is hidden again afterwards.
    assert "settings.py" in flow.findings.read_text()
    assert not (flow.space / "settings.py").exists()

    report = flow.report(1)
    files = ["README.md", ".docfiel/config.json", ".docfiel/manifest.json"]
    commit = flow.json(
        "workspace", "commit", "--root", flow.space, "--message", "docs: x", *files
    )
    (flow.space / "cover-dark.svg").unlink()
    flow.json("workspace", "remove", "--root", flow.space)

    assert "1 de 3" in report
    assert "1 min 5 s" in report
    assert report.index("Pendiente") < report.index("Existe")
    assert FAKE_TOKEN not in report + flow.scan.read_text() + flow.findings.read_text()
    # The branch has the documents, and the person has everything as it was.
    changed = git(repo, "diff", "--name-only", head, commit["branch"]).splitlines()
    assert changed == sorted(files)
    assert "Written by Ana" in git(repo, "show", f"{commit['branch']}:README.md")
    assert not flow.space.exists()
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert (git(repo, "rev-parse", "HEAD"), git(repo, "status", "--porcelain")) == (head, status)
    assert (repo / "README.md").read_text() == "not saved yet\n"
    assert git(repo, "ls-remote", "origin") == ""


def test_stops_correcting_after_three_attempts(run_cli, repo):
    flow = Flow(run_cli, repo)
    attempts = flow.temp / "attempts.json"
    steps = []
    for number in range(4):
        flow.write(f"npm run wrong{number}")
        steps.append(json.loads(flow.verify("--attempts", attempts).stdout)["next"])

    assert steps == ["correct", "correct", "correct", "stop"]
    assert flow.verify("--attempts", attempts).returncode == 2
    report = flow.report(3)
    assert "3 de 3" in report
    assert "wrong3" in report[report.index("Pendiente") : report.index("Existe")]


def test_a_repository_without_code_leaves_nothing_behind(run_cli, tmp_path, repo):
    git(repo, "rm", "-q", "-f", "main.js", "settings.py")
    git(repo, "commit", "-q", "-m", "only texts")
    created = json.loads(run_cli("workspace", "create", "--root", str(repo)).stdout)

    scan = run_cli("scan", "--root", created["path"], "--out", str(tmp_path / "scan.json"))
    assert scan.returncode == 1
    assert run_cli("workspace", "remove", "--root", created["path"]).returncode == 0
    git(repo, "branch", "-d", created["branch"])

    assert git(repo, "branch", "--format=%(refname:short)") == "main"


def test_a_readme_with_a_secret_is_left_to_the_person(run_cli, tmp_path, repo):
    (repo / "README.md").write_text(f"# Shop\n\nexport TOKEN={FAKE_TOKEN}\n")
    git(repo, "commit", "-q", "-am", "with a token")
    before = git(repo, "show-ref"), git(repo, "status", "--porcelain")
    created = json.loads(run_cli("workspace", "create", "--root", str(repo)).stdout)
    space, scan = created["path"], str(tmp_path / "scan.json")
    run_cli("scan", "--root", space, "--out", scan)

    hidden = json.loads(run_cli("workspace", "hide", "--root", space, "--scan", scan).stdout)
    assert "README.md" in hidden["hidden"]
    assert run_cli("workspace", "remove", "--root", space).returncode == 0
    git(repo, "branch", "-d", created["branch"])

    assert (git(repo, "show-ref"), git(repo, "status", "--porcelain")) == before
    assert re.search(r"`hidden`.*README\.md.*\*\*stop\*\*", SKILL.read_text())


def test_the_skill_uses_only_commands_that_exist(run_cli):
    text = SKILL.read_text()
    calls = set(re.findall(r'run\.py" (\w+)(?: (create|hide|commit|remove|restore|record|status|language)\b)?', text))
    listed = run_cli("--help").stdout

    assert {command for command, _ in calls} == {"scan", "verify", "sections", "workspace", "report"}
    for command, action in sorted(calls):
        assert f"  {command} " in listed
        assert run_cli(command, *([action] if action else []), "--help").returncode == 0
    for option in set(re.findall(r"(?<=\s)--[a-z][a-z-]+", text)):
        helps = [run_cli(c, *([a] if a else []), "--help").stdout for c, a in calls]
        assert any(option in text for text in helps), option


def test_the_skill_never_pushes_and_asks_for_the_language():
    text = SKILL.read_text()

    assert "disable-model-invocation: true" in text
    assert "AskUserQuestion" in text
    assert not re.search(r"^\s*git push", text, re.MULTILINE)
