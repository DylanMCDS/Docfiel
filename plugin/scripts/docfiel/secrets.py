"""Finds secrets by the name of the file and by the shape of the text.

It is a filter, not a guarantee: a secret with no known shape and no telling name passes.
Callers must never print `Secret.value`.
"""

import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

_TEMPLATE_SUFFIXES = (".example", ".sample", ".template", ".dist", ".defaults")
_SECRET_NAMES = frozenset(
    [
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
        ".netrc",
        ".pgpass",
        ".htpasswd",
        "credentials.json",
        "client_secret.json",
        "service-account.json",
        "serviceaccountkey.json",
    ]
)
_SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".kdbx")
# In these files a value needs no quotes.
_CONFIG_SUFFIXES = (".yml", ".yaml", ".ini", ".cfg", ".conf", ".toml", ".properties")

_SHAPES = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    (
        "GitHub token",
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_\w{50,255})"),
    ),
    ("GitLab token", re.compile(r"\bglpat-[\w-]{20,100}")),
    ("Slack token", re.compile(r"\bxox[abeoprs]-[A-Za-z0-9-]{10,250}")),
    ("Google API key", re.compile(r"\bAIza[\w-]{35}")),
    ("Stripe key", re.compile(r"\b[rs]k_live_[A-Za-z0-9]{16,250}")),
    ("API key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,250}")),
    (
        "JSON web token",
        re.compile(r"\beyJ[\w-]{10,2000}\.eyJ[\w-]{10,4000}\.[\w-]{10,1000}"),
    ),
]
_URL_PASSWORD = re.compile(
    r"\b[a-z][a-z0-9+.-]{1,20}://[^\s/:@'\"]{0,100}:([^\s/@'\"]{3,200})@", re.IGNORECASE
)
_NAMED = (
    r"(?:passw(?:or)?d|passwd|secret|token|api_?-?key|access_?-?key|private_?-?key)"
    r"[\w.-]{0,40}[\"']?\s{0,20}(?::|=>|=)\s{0,20}"
)
_QUOTED = re.compile(_NAMED + r"([\"'])((?:(?!\1).){8,500})\1", re.IGNORECASE)
_UNQUOTED = re.compile(_NAMED + r"([\"']?)([^\s\"'#]{8,500})", re.IGNORECASE)
_PLACEHOLDER = re.compile(
    r"example|change|your|placeholder|dummy|sample|replace|todo|xxx|\*\*\*|\.\.\.|[<>{}$()\[\]\s]"
    r"|^(?:postgres|password|passwd|pass|root|admin|user|secret|test|guest)[\w-]{0,3}$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Secret:
    kind: str
    line: int
    value: str = field(repr=False)


def is_secret_file(name):
    """True when the file exists to hold secrets, whatever it contains."""
    name = PurePosixPath(name).name.lower()
    if name.endswith(_TEMPLATE_SUFFIXES):
        return False
    return (
        name == ".env"
        or name.startswith(".env.")
        or name in _SECRET_NAMES
        or name.endswith(_SECRET_SUFFIXES)
    )


def find_secrets(name, text):
    """Return the secrets written in `text`, the content of the file `name`."""
    name = PurePosixPath(name).name.lower()
    is_config = name.startswith(".env") or name.endswith(_CONFIG_SUFFIXES)
    found = {}
    for number, line in enumerate(text.split("\n"), 1):
        for kind, value in _in_line(line, _UNQUOTED if is_config else _QUOTED):
            found.setdefault((number, value), Secret(kind, number, value))
    return list(found.values())


def _in_line(line, named):
    for kind, shape in _SHAPES:
        for match in shape.finditer(line):
            yield kind, match[0]
    for match in _URL_PASSWORD.finditer(line):
        if not _PLACEHOLDER.search(match[1]):
            yield "password in a URL", match[1]
    for match in named.finditer(line):
        value = match[2]
        # A real secret mixes letters and digits; a word on its own is usually a name.
        if (
            re.search(r"\d", value)
            and re.search(r"[A-Za-z]", value)
            and not _PLACEHOLDER.search(value)
        ):
            yield "value of a secret", value
