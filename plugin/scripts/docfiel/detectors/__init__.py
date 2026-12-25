"""Detectors: one module per ecosystem, discovered by `docfiel.registry`.

A detector is any module here whose name does not start with "_" and that defines:

    def detect(root: Path, files: list[Path]) -> Iterable[Fact]

`files` are the product files already filtered by the scan, relative to `root`.
A detector must not walk the repository on its own: that would bypass the filters
for secrets and tooling folders.
"""
