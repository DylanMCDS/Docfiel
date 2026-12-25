import json
import subprocess

import docfiel.detectors
import pytest
from docfiel import files, scan, secrets
from docfiel.model import Fact, Finding, loads

# Built in pieces so that no secret scanner takes these fakes for real ones.
FAKE_AWS = "AKIA" + "Q7RT2MZK9WXB4LNP"
FAKE_GITHUB = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"
FAKE_PASSWORD = "tr0ub4dor" + "-horse-9"
FAKE_KEY_HEADER = "-----BEGIN " + "RSA PRIVATE KEY-----"


@pytest.fixture
def repo(tmp_path):
    """A function that creates a Git repository with the given tracked files."""
    root = tmp_path / "repo"

    def create(contents):
        for name, content in contents.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(
                content if isinstance(content, bytes) else content.encode()
            )
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "-A", "-f"], check=True)
        return root

    return create


@pytest.fixture
def detector(tmp_path, monkeypatch):
    """Install one detector that reports each line of each file it receives."""
    package = tmp_path / "detectors"
    package.mkdir()
    (package / "zz_lines.py").write_text(
        "from docfiel.model import Fact\n"
        "def detect(root, files):\n"
        "    for file in files:\n"
        "        lines = (root / file).read_text(errors='replace').splitlines()\n"
        "        for number, line in enumerate(lines, 1):\n"
        "            if line.strip():\n"
        "                yield Fact('command', line, file.as_posix(), number)\n"
    )
    monkeypatch.setattr(docfiel.detectors, "__path__", [str(package)])
    yield
    scan.sys.modules.pop("docfiel.detectors.zz_lines", None)


def listed(root):
    return [path.as_posix() for path in files.product_files(root).files]


def messages(findings, file):
    return [finding.message for finding in findings if finding.file == file]


def test_ignores_tooling_folders(repo):
    root = repo(
        {
            "app/main.py": "print(1)\n",
            "README.md": "# App\n",
            ".uak/bin/tool.py": "x\n",
            ".claude/skills/a.md": "x\n",
            ".agents/a.py": "x\n",
            ".codex/config.toml": "x\n",
            "packages/web/.cursor/rules.md": "x\n",
            "AGENTS.md": "x\n",
            "CLAUDE.md": "x\n",
        }
    )

    assert listed(root) == ["README.md", "app/main.py"]


def test_ignores_dependencies_and_build_output_and_says_so(repo):
    root = repo(
        {
            "src/index.ts": "x\n",
            "node_modules/a/index.js": "x\n",
            "web/dist/bundle.js": "x\n",
            "web/dist/bundle.css": "x\n",
            "app/__pycache__/main.pyc": "x\n",
        }
    )

    listing = files.product_files(root)

    assert [path.as_posix() for path in listing.files] == ["src/index.ts"]
    assert "2 files" in messages(listing.findings, "web/dist")[0]
    assert messages(listing.findings, "node_modules")


def test_lists_only_tracked_files(repo):
    root = repo({"a.py": "x\n"})
    (root / "notes.py").write_text("x\n")

    assert listed(root) == ["a.py"]


def test_does_not_follow_symbolic_links(repo, tmp_path):
    outside = tmp_path / "outside.py"
    outside.write_text("SECRET\n")
    root = tmp_path / "repo"
    root.mkdir()
    (root / "link.py").symlink_to(outside)
    repo({"a.py": "x\n"})

    listing = files.product_files(root)

    assert [path.as_posix() for path in listing.files] == ["a.py"]
    assert messages(listing.findings, "link.py")


def test_skips_oversized_files_and_says_so(repo):
    root = repo({"a.py": "x\n", "data/big.json": b"0" * (files.MAX_BYTES + 1)})

    listing = files.product_files(root)

    assert [path.as_posix() for path in listing.files] == ["a.py"]
    assert "size" in messages(listing.findings, "data/big.json")[0]


def test_stops_when_the_branch_has_no_product_code(repo, run_cli, tmp_path):
    root = repo(
        {"README.md": "# Soon\n", ".uak/bin/tool.py": "x\n", "node_modules/a.js": "x\n"}
    )
    out = tmp_path / "facts.json"

    result = run_cli("scan", "--root", str(root), "--out", str(out))

    assert result.returncode == 1
    assert "no product code" in result.stderr
    assert result.stdout == ""
    assert not out.exists()


def test_exits_2_outside_a_git_repository(run_cli, tmp_path):
    result = run_cli("scan", "--root", str(tmp_path))

    assert result.returncode == 2
    assert "Git repository" in result.stderr
    assert "Traceback" not in result.stderr


def test_writes_facts_and_findings_in_one_document(repo, detector, tmp_path, capsys):
    root = repo(
        {"a.py": "hello\nhello\nbye\n", "big.txt": b"0" * (files.MAX_BYTES + 1)}
    )
    out = tmp_path / "facts.json"

    assert scan.main(["--root", str(root)]) == 0
    printed = capsys.readouterr().out
    assert scan.main(["--root", str(root), "--out", str(out)]) == 0

    assert out.read_text(encoding="utf-8") == printed
    # The second "hello" repeats the id of the first one.
    assert loads(Fact, printed) == [
        Fact("command", "hello", "a.py", 1),
        Fact("command", "bye", "a.py", 3),
    ]
    assert messages(loads(Finding, printed), "big.txt")


def test_never_writes_secret_values(repo, detector, capsys):
    root = repo(
        {
            "app.py": f'print("hi")\nAWS = "{FAKE_AWS}"\npassword = "{FAKE_PASSWORD}"\n',
            "deploy.yml": f"env:\n  db_password: {FAKE_PASSWORD}\n",
            "ci.sh": f"curl -H {FAKE_GITHUB} https://api.example.com\n",
            "db.py": f'URL = "postgres://admin:{FAKE_PASSWORD}@db.internal/app"\n',
            ".env": "PLAIN=only-in-env\n",
            "certs/server.pem": f"{FAKE_KEY_HEADER}\nMIIEabc\n",
        }
    )

    code = scan.main(["--root", str(root)])

    captured = capsys.readouterr()
    output = captured.out + captured.err
    assert code == 0
    for secret in (FAKE_AWS, FAKE_GITHUB, FAKE_PASSWORD, "only-in-env", "MIIEabc"):
        assert secret not in output
    facts = loads(Fact, captured.out)
    assert Fact("command", 'print("hi")', "app.py", 1) in facts
    reported = {f.file for f in loads(Finding, captured.out) if f.check == "secrets"}
    assert reported == {
        "app.py",
        "deploy.yml",
        "ci.sh",
        "db.py",
        ".env",
        "certs/server.pem",
    }


def test_a_secret_finding_says_the_line_and_not_the_value():
    found = secrets.find_secrets("config.py", f'a = 1\ntoken = "{FAKE_PASSWORD}"\n')

    assert [(secret.line, secret.value) for secret in found] == [(2, FAKE_PASSWORD)]


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("a.py", 'password = os.environ["DB_PASSWORD"]'),
        ("a.py", 'API_KEY = "your-api-key-123"'),
        ("a.ts", "function login(token: string, password: string) {}"),
        ("a.yml", "password: ${DB_PASSWORD_1}"),
        ("a.yml", "token: ${{ secrets.TOKEN1 }}"),
        (".env.example", "API_KEY=changeme123\nSECRET=\n"),
        ("a.py", 'URL = "postgres://postgres:postgres@localhost/app"'),
        ("README.md", "https://example.com/a:b@c"),
    ],
)
def test_placeholders_are_not_secrets(name, text):
    assert secrets.find_secrets(name, text) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (".env", True),
        ("api/.env.production", True),
        (".env.example", False),
        ("web/.env.sample", False),
        ("id_rsa", True),
        ("keys/app.p12", True),
        ("environment.py", False),
        ("key.py", False),
    ],
)
def test_recognizes_the_files_that_hold_secrets(name, expected):
    assert secrets.is_secret_file(name) is expected


def test_a_detector_cannot_report_a_file_it_did_not_receive(
    repo, tmp_path, monkeypatch
):
    package = tmp_path / "bad"
    package.mkdir()
    (package / "zz_bad.py").write_text(
        "from docfiel.model import Fact\n"
        "def detect(root, files):\n"
        "    return [Fact('command', 'x', '.env', 1)]\n"
    )
    monkeypatch.setattr(docfiel.detectors, "__path__", [str(package)])
    root = repo({"a.py": "x\n", ".env": "A=1\n"})
    error = None

    try:
        scan.scan(root)
    except scan.DetectorError as raised:
        error = str(raised)
    scan.sys.modules.pop("docfiel.detectors.zz_bad", None)

    assert error is not None
    assert "zz_bad" in error


def test_scanning_does_not_change_the_repository(repo, detector, capsys):
    root = repo({"a.py": "x\n"})
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

    scan.main(["--root", str(root)])

    assert json.loads(capsys.readouterr().out)["schema_version"] == 1
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_reports_a_name_that_the_contract_cannot_hold(repo):
    root = repo({"a.py": "x\n", "odd\\name.py": "x\n"})

    listing = files.product_files(root)

    assert [path.as_posix() for path in listing.files] == ["a.py"]
    assert [finding.file for finding in listing.findings] == ["odd\ufffdname.py"]
