"""Discovery of detectors and checks."""

import importlib
import pkgutil


def discover(package):
    """Return the plugin modules inside `package`, sorted by name.

    Adding a file to the package is enough to register it. Names starting with "_"
    are helpers. A module that fails to import raises: a check that silently did not
    run would look like a check that passed.
    """
    names = sorted(
        info.name
        for info in pkgutil.iter_modules(package.__path__)
        if not info.name.startswith("_")
    )
    return [importlib.import_module(f"{package.__name__}.{name}") for name in names]
