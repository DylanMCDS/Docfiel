import json
import subprocess
from pathlib import Path

import pytest
from docfiel import scan, workspace
from docfiel.model import Fact, Finding, Section, content_hash, dumps

# Built in pieces so that no secret scanner takes it for a real one.
FAKE_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


def git(folder, *args):
    done = subprocess.run(
        ["git", "-C", str(folder), *args], check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for name, value in {"NAME": "Ana", "EMAIL": "ana@example.com"}.items():
        monkeypatch.setenv(f"GIT_AUTHOR_{name}", value)
        monkeypatch.setenv(f"GIT_COMMITTER_{name}", value)
    root = tmp_path / "shop"
    root.mkdir()
    git(tmp_path, "init", "-q", "-b", "main", str(root))
    (root / "app.py").write_text("print('v1')\n")
    (root / "config.py").write_text("TOKEN = 1\n")
    (root / "README.md").write_text("# Shop\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "first")
    return root


def run(capsys, *args):
    """Run the command as the skill does: (exit code, JSON of its output or None, errors)."""
    code = workspace.main([str(arg) for arg in args])
    captured = capsys.readouterr()
    return (
        code,
        json.loads(captured.out) if captured.out.strip() else None,
        captured.err,
    )


@pytest.fixture
def space(repo, capsys):
    code, created, _ = run(capsys, "create", "--root", repo)
    assert code == 0
    return Path(created["path"])


def hide(capsys, space, *files):
    """Hide the files that a scan reports, together with a finding of another check."""
    findings = [
        Finding("secrets", "warning", file, 1, "Possible secret.", "exists")
        for file in files
    ]
    findings.append(
        Finding("scan", "warning", "app.py", None, "Not analyzed.", "exists")
    )
    facts = space.parent / "facts.json"
    facts.write_text(dumps(Finding, findings))
    return run(capsys, "hide", "--root", space, "--scan", facts)


def test_leaves_uncommitted_changes_untouched(repo, capsys):
    (repo / "app.py").write_text("print('v2')\n")
    (repo / "config.py").write_text("TOKEN = 2\n")
    git(repo, "add", "config.py")
    (repo / "notes.txt").write_text("mine\n")
    before = (
        git(repo, "status", "--porcelain"),
        git(repo, "rev-parse", "HEAD", "main"),
    )

    code, created, _ = run(capsys, "create", "--root", repo)
    space = Path(created["path"])
    (space / "README.md").write_text("# Shop\n\nNew.\n")
    committed, _, _ = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert (code, committed) == (0, 0)
    assert (
        git(repo, "status", "--porcelain"),
        git(repo, "rev-parse", "HEAD", "main"),
    ) == before
    assert git(repo, "branch", "--show-current") == "main"
    assert (repo / "app.py").read_text() == "print('v2')\n"
    assert (repo / "README.md").read_text() == "# Shop\n"
    assert (space / "app.py").read_text() == "print('v1')\n"
    assert created["uncommitted_changes"] is True


def test_the_worktree_is_outside_the_repository_in_its_own_branch(repo, space):
    assert not space.is_relative_to(repo)
    assert git(space, "branch", "--show-current") == "docfiel-docs"
    assert git(repo, "status", "--porcelain") == ""


def test_a_second_run_does_not_reuse_the_branch_or_the_folder(repo, space, capsys):
    _, second, _ = run(capsys, "create", "--root", repo)

    assert second["path"] != str(space)
    assert second["branch"] == "docfiel-docs-2"
    assert second["uncommitted_changes"] is False


def test_can_start_from_a_folder_of_the_repository(repo, capsys):
    (repo / "docs").mkdir()

    code, created, _ = run(capsys, "create", "--root", repo / "docs")

    assert code == 0
    assert (Path(created["path"]) / "app.py").is_file()


def test_explains_what_is_missing_to_create_it(tmp_path, capsys):
    outside, _, no_repository = run(capsys, "create", "--root", tmp_path)
    git(tmp_path, "init", "-q", str(tmp_path / "empty"))
    empty, _, no_commits = run(capsys, "create", "--root", tmp_path / "empty")

    assert (outside, empty) == (2, 2)
    assert "Git repository" in no_repository
    assert "commit" in no_commits


@pytest.mark.parametrize(
    "name",
    [
        "../shop/app.py",
        "/etc/passwd",
        "docs/../../x.md",
        "link/a.md",
        "file-link.md",
        ".git",
        ".GIT/config",
        ".",
    ],
)
def test_rejects_paths_outside_the_worktree(repo, space, capsys, name):
    (space / "link").symlink_to(repo)
    (space / "file-link.md").symlink_to(repo / "README.md")
    (repo / "a.md").write_text("x\n")
    head = git(space, "rev-parse", "HEAD")
    raised = None

    try:
        workspace.inside(space, name)
    except workspace.WorkspaceError as error:
        raised = str(error)
    code, _, _ = run(capsys, "commit", "--root", space, "--message", "docs: x", name)

    assert raised is not None
    assert code == 2
    assert git(space, "rev-parse", "HEAD") == head


def test_accepts_a_document_that_does_not_exist_yet(space):
    assert (
        workspace.inside(space, "docs/guide/new.md")
        == space.resolve() / "docs/guide/new.md"
    )


def test_never_commits_the_removed_secret_files(space, capsys):
    code, hidden, _ = hide(capsys, space, "config.py")
    (space / "README.md").write_text("# Better\n")

    committed, result, _ = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert (code, committed) == (0, 0)
    assert hidden["hidden"] == ["config.py"]
    assert not (space / "config.py").exists()
    assert (space / "app.py").exists()
    assert git(space, "show", "--name-status", "--format=%s", "HEAD").split("\n") == [
        "docs: x",
        "",
        "M\tREADME.md",
    ]
    assert git(space, "show", "HEAD:config.py") == "TOKEN = 1"
    assert result["commit"] == git(space, "rev-parse", "HEAD")


def test_does_not_commit_over_a_hidden_file(space, capsys):
    hide(capsys, space, "README.md")
    (space / "README.md").write_text("# Without the original text\n")

    code, _, error = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert code == 2
    assert "README.md" in error


def test_puts_the_hidden_files_back(space, capsys):
    hide(capsys, space, "config.py")

    code, shown, _ = run(capsys, "restore", "--root", space)

    assert (code, shown["restored"]) == (0, ["config.py"])
    assert (space / "config.py").read_text() == "TOKEN = 1\n"
    assert git(space, "status", "--porcelain") == ""


def test_hiding_does_not_delete_through_a_link(repo, space, capsys):
    (space / "link").symlink_to(repo)

    code, _, _ = hide(capsys, space, "link/config.py")

    assert code == 2
    assert (repo / "config.py").exists()


def test_does_not_commit_a_document_with_a_secret(space, capsys):
    (space / "README.md").write_text(f"Use {FAKE_TOKEN}\n")
    (space / ".env").write_text("A=1\n")
    head = git(space, "rev-parse", "HEAD")

    found, _, error = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )
    env, _, _ = run(capsys, "commit", "--root", space, "--message", "docs: x", ".env")

    assert (found, env) == (2, 2)
    assert "README.md:1" in error
    assert FAKE_TOKEN not in error
    assert git(space, "rev-parse", "HEAD") == head


def test_only_works_in_a_worktree_that_it_created(repo, capsys):
    (repo / "README.md").write_text("# Mine\n")

    commit, _, error = run(
        capsys, "commit", "--root", repo, "--message", "docs: x", "README.md"
    )
    hidden, _, _ = hide(capsys, repo, "config.py")
    removed, _, _ = run(capsys, "remove", "--root", repo)

    assert (commit, hidden, removed) == (2, 2, 2)
    assert "workspace create" in error
    assert (repo / "config.py").exists()
    assert git(repo, "status", "--porcelain") == "M README.md"


def test_does_not_run_the_hooks_of_the_repository(repo, tmp_path, capsys):
    marker = tmp_path / "ran"
    hooks = repo / "hooks"
    hooks.mkdir()
    for name in (
        "post-checkout",
        "pre-commit",
        "commit-msg",
        "post-commit",
        "post-index-change",
    ):
        (hooks / name).write_text(f"#!/bin/sh\ntouch '{marker}'\n")
        (hooks / name).chmod(0o755)
    git(repo, "config", "core.hooksPath", str(hooks))
    git(repo, "config", "core.fsmonitor", str(hooks / "pre-commit"))

    _, created, _ = run(capsys, "create", "--root", repo)
    space = Path(created["path"])
    (space / "README.md").write_text("# New\n")
    hide(capsys, space, "config.py")
    code, _, _ = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )
    run(capsys, "remove", "--root", space)

    assert code == 0
    assert not marker.exists()


def test_never_pushes(repo, tmp_path, capsys):
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", str(remote))
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "config", "push.autoSetupRemote", "true")

    _, created, _ = run(capsys, "create", "--root", repo)
    space = Path(created["path"])
    (space / "README.md").write_text("# New\n")
    code, _, _ = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert code == 0
    assert git(remote, "for-each-ref") == ""


def test_removing_the_worktree_keeps_the_branch(repo, space, capsys):
    (space / "README.md").write_text("# New\n")
    hide(capsys, space, "config.py")
    run(capsys, "commit", "--root", space, "--message", "docs: x", "README.md")

    code, removed, _ = run(capsys, "remove", "--root", space)

    assert code == 0
    assert not space.exists()
    assert git(repo, "log", "-1", "--format=%s", removed["branch"]) == "docs: x"


def test_does_not_remove_a_worktree_with_work_that_is_not_committed(space, capsys):
    (space / "README.md").write_text("# Not saved\n")

    code, _, error = run(capsys, "remove", "--root", space)

    assert code == 2
    assert "README.md" in error
    assert (space / "README.md").read_text() == "# Not saved\n"


def test_says_so_when_there_is_nothing_to_commit(space, capsys):
    code, _, error = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert code == 2
    assert "no changes" in error


def test_the_environment_of_another_git_command_does_not_redirect_it(
    repo, tmp_path, monkeypatch, capsys
):
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "other.git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "other-index"))

    code, created, _ = run(capsys, "create", "--root", repo)

    assert code == 0
    assert (Path(created["path"]) / "app.py").is_file()


def test_hides_what_a_real_scan_finds(repo, tmp_path, capsys):
    (repo / "config.py").write_text(f'TOKEN = "{FAKE_TOKEN}"\n')
    (repo / ".env").write_text("A=1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "secrets")
    _, created, _ = run(capsys, "create", "--root", repo)
    space, out = Path(created["path"]), tmp_path / "facts.json"

    assert scan.main(["--root", str(space), "--out", str(out)]) == 0
    code, hidden, _ = run(capsys, "hide", "--root", space, "--scan", out)
    (space / "README.md").write_text("# New\n")
    committed, _, _ = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert (code, committed) == (0, 0)
    assert hidden["hidden"] == [".env", "config.py"]
    assert not (space / "config.py").exists()
    assert not (space / ".env").exists()
    assert git(space, "show", "--name-status", "--format=", "HEAD") == "M\tREADME.md"


@pytest.fixture
def ignoring(repo, capsys):
    """A worktree of a repository that ignores docs/."""
    (repo / ".gitignore").write_text("docs/\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "ignore")
    _, created, _ = run(capsys, "create", "--root", repo)
    space = Path(created["path"])
    (space / "docs").mkdir()
    (space / "docs/guide.md").write_text("# Guide\n")
    return space


def test_does_not_lose_a_document_that_git_ignores(ignoring, capsys):
    committed, _, reason = run(
        capsys, "commit", "--root", ignoring, "--message", "docs: x", "docs/guide.md"
    )
    removed, _, pending = run(capsys, "remove", "--root", ignoring)

    assert (committed, removed) == (2, 2)
    assert "docs/guide.md" in reason
    assert "ignore" in reason
    assert "docs/" in pending
    assert (ignoring / "docs/guide.md").read_text() == "# Guide\n"


def test_does_not_hide_a_file_that_no_commit_can_give_back(ignoring, capsys):
    code, _, error = hide(capsys, ignoring, "docs/guide.md")

    assert code == 2
    assert "docs/guide.md" in error
    assert (ignoring / "docs/guide.md").exists()


def test_does_not_delete_a_hidden_file_that_was_written_again(space, capsys):
    hide(capsys, space, "config.py")
    (space / "config.py").write_text("TOKEN = 3\n")

    code, _, _ = hide(capsys, space, "config.py")

    assert code == 2
    assert (space / "config.py").read_text() == "TOKEN = 3\n"


def test_a_commit_that_is_refused_leaves_nothing_staged(space, capsys):
    (space / "README.md").write_text("# New\n")
    (space / "app.py").write_text("print('v3')\n")
    git(space, "add", "app.py")

    code, _, _ = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert code == 2
    assert git(space, "diff", "--cached", "--name-only") == "app.py"


@pytest.mark.parametrize("checkout", [["-b", "other"], ["--detach"]])
def test_does_not_commit_in_another_branch(space, capsys, checkout):
    git(space, "checkout", "-q", *checkout)
    (space / "README.md").write_text("# New\n")
    head = git(space, "rev-parse", "HEAD")

    code, _, error = run(
        capsys, "commit", "--root", space, "--message", "docs: x", "README.md"
    )

    assert code == 2
    assert "docfiel-docs" in error
    assert git(space, "rev-parse", "HEAD") == head


SECRET_NAMES = [
    Fact("env_var", "WORKER_TOKEN", ".env.example", 1),
    Fact("env_var", "ANTHROPIC_API_KEY", "worker/config.py", 7),
    Fact("env_var", None, "app.py", 1, "not_detected"),
]


def commit_manifest(capsys, space, facts):
    """Commit a manifest with one section that was written from `facts`, a map of ids to hashes."""
    manifest = space / ".docfiel" / "manifest.json"
    manifest.parent.mkdir()
    section = Section("setup", "README.md", content_hash("text"), facts)
    manifest.write_text(dumps(Section, [section]))
    return run(
        capsys,
        "commit",
        "--root",
        space,
        "--message",
        "docs: x",
        ".docfiel/manifest.json",
    )


def test_commits_a_manifest_with_the_names_of_secret_variables(space, capsys):
    code, _, error = commit_manifest(
        capsys, space, {fact.id: fact.hash for fact in SECRET_NAMES}
    )

    assert (code, error) == (0, "")
    assert (
        git(space, "show", "--name-only", "--format=", "HEAD")
        == ".docfiel/manifest.json"
    )


@pytest.mark.parametrize(
    ("name", "value"),
    [
        (f"script:package.json:{FAKE_TOKEN}", "0" * 64),
        # It has the shape of a hash, but it is not the one of its fact.
        (SECRET_NAMES[0].id, "4f9a1c07" * 8),
        (SECRET_NAMES[0].id, SECRET_NAMES[1].hash),
    ],
)
def test_still_rejects_a_secret_in_the_manifest(space, capsys, name, value):
    good = {SECRET_NAMES[2].id: SECRET_NAMES[2].hash}

    code, _, error = commit_manifest(capsys, space, {**good, name: value})

    assert code == 2
    assert ".docfiel/manifest.json:" in error
    assert "possible secret" in error
    assert FAKE_TOKEN not in error
    assert value not in error
