import subprocess
import sys
from pathlib import Path

import pytest

RUN = Path(__file__).parent.parent / "plugin" / "scripts" / "run.py"


@pytest.fixture
def run_cli():
    """Run `run.py` the way the skills do: as a separate process."""

    def run(*args):
        return subprocess.run(
            [sys.executable, str(RUN), *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )

    return run
