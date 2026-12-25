"""Single entry point of the Docfiel scripts: `python3 run.py COMMAND [ARGS]`.

Each command lives in `docfiel/COMMAND.py` and defines `main(argv) -> int`.
Exit codes: 0 no errors, 1 findings, 2 misuse or unsupported environment.

Keep this file free of recent syntax: an old Python must be able to parse it to
reach the version message.
"""

import importlib
import importlib.util
import sys

MIN_PYTHON = (3, 11)
COMMANDS = {
    "scan": "Collect the facts of the repository.",
    "verify": "Check the documents against the facts, without a model.",
    "sections": "Record the generated sections, their facts and the language.",
    "workspace": "Prepare the clean worktree where the documents are written.",
    "report": "Summarize what was verified and what was not.",
}


def usage():
    lines = ["Usage: run.py COMMAND [ARGS]", "", "Commands:"]
    lines += [f"  {name:<10} {text}" for name, text in COMMANDS.items()]
    return "\n".join(lines)


def fail(message):
    print("docfiel: " + message, file=sys.stderr)
    return 2


def main(argv, version=sys.version_info):
    if tuple(version[:2]) < MIN_PYTHON:
        return fail(
            f"Python {version[0]}.{version[1]} is not supported. Install Python 3.11 or later "
            "(https://www.python.org/downloads/) and run the command again with it."
        )
    if not argv:
        return fail("missing command.\n" + usage())
    command = argv[0]
    if command in ("-h", "--help"):
        print(usage())
        return 0
    if command not in COMMANDS:
        return fail(f"unknown command '{command}'.\n{usage()}")
    module = "docfiel." + command
    # find_spec instead of catching ImportError, which would hide errors inside the command.
    if importlib.util.find_spec(module) is None:
        return fail(f"'{command}' is not available in this version of Docfiel.")
    return importlib.import_module(module).main(argv[1:])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
