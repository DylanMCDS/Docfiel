"""Checks: one module per kind of claim, discovered by `docfiel.registry`.

A check is any module here whose name does not start with "_" and that defines:

    def check(root: Path, docs: list[Path], facts: list[Fact]) -> Iterable[Finding]

`docs` are the documents to verify, relative to `root`. A check never runs commands
from the repository and never uses the network.
"""
