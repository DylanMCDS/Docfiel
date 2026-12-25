import docfiel.checks
import docfiel.detectors
import pytest
import run
from docfiel.registry import discover


def test_lists_the_available_commands(run_cli):
    result = run_cli("--help")

    assert result.returncode == 0
    listed = {line.split()[0] for line in result.stdout.splitlines() if line.startswith("  ")}
    assert {"scan", "verify", "workspace", "report"} <= listed


def test_exits_2_on_an_unknown_command(run_cli):
    result = run_cli("publish")

    assert result.returncode == 2
    assert "publish" in result.stderr
    assert "scan" in result.stderr


def test_exits_2_without_a_command(run_cli):
    result = run_cli()

    assert result.returncode == 2
    assert "scan" in result.stderr


def test_exits_2_and_says_what_to_do_on_an_old_python(capsys):
    code = run.main(["--help"], version=(3, 10, 14))

    captured = capsys.readouterr()
    assert code == 2
    assert "3.10" in captured.err
    assert "Install Python 3.11" in captured.err
    assert captured.out == ""


def test_passes_arguments_and_exit_code_to_the_command_module(tmp_path, monkeypatch):
    (tmp_path / "scan.py").write_text("def main(argv):\n    return len(argv)\n")
    monkeypatch.setattr(docfiel, "__path__", [str(tmp_path)])
    monkeypatch.delitem(run.sys.modules, "docfiel.scan", raising=False)

    code = run.main(["scan", "--root", ".", "--json"])

    run.sys.modules.pop("docfiel.scan", None)
    assert code == 3


def test_exits_2_when_the_command_is_not_implemented_yet(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(docfiel, "__path__", [str(tmp_path)])
    monkeypatch.delitem(run.sys.modules, "docfiel.report", raising=False)

    code = run.main(["report"])

    assert code == 2
    assert "'report' is not available" in capsys.readouterr().err


@pytest.mark.parametrize("package", [docfiel.detectors, docfiel.checks])
def test_discovers_a_new_detector_without_registration(package, tmp_path, monkeypatch):
    (tmp_path / "zz_new.py").write_text("NAME = 'new'\n")
    (tmp_path / "_helper.py").write_text("raise RuntimeError('helpers are not plugins')\n")
    monkeypatch.setattr(package, "__path__", [*package.__path__, str(tmp_path)])

    found = discover(package)

    run.sys.modules.pop(f"{package.__name__}.zz_new", None)
    names = [module.__name__.rpartition(".")[2] for module in found]
    assert "zz_new" in names
    assert "_helper" not in names
    assert names == sorted(names)


def test_a_broken_detector_is_not_skipped_silently(tmp_path, monkeypatch):
    (tmp_path / "zz_broken.py").write_text("raise RuntimeError('broken detector')\n")
    monkeypatch.setattr(docfiel.detectors, "__path__", [str(tmp_path)])

    with pytest.raises(RuntimeError, match="broken detector"):
        discover(docfiel.detectors)
