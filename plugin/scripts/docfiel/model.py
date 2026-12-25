"""The contract between the scan, the checks, the sections and the report.

The fields, the vocabulary and the rules are documented in `docs/contracts/model.md`.
Objects validate themselves on creation, so an invalid one cannot be written or read.
"""

import hashlib
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass

SCHEMA_VERSION = 1

KINDS = (
    "language",
    "runtime",
    "framework",
    "package_manager",
    "dependency",
    "script",
    "command",
    "option",
    "route",
    "env_var",
)
CONFIDENCES = ("detected", "not_detected")
SEVERITIES = ("ok", "warning", "error")
LEVELS = ("exists", "executed", "unverifiable")

_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_SECTION_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_WINDOWS_PATH = re.compile(r"\\|^[A-Za-z]:")
_HASH = re.compile(r"[0-9a-f]{64}")


class ContractError(ValueError):
    """The data does not follow the contract."""


@dataclass(frozen=True)
class Fact:
    """Something the scan read in the repository, or looked for in `file` and did not recognize."""

    kind: str
    value: str | None
    file: str
    line: int
    confidence: str = "detected"

    def __post_init__(self):
        _one_of("kind", self.kind, KINDS)
        _one_of("confidence", self.confidence, CONFIDENCES)
        _path(self.file)
        _line(self.line)
        if self.confidence == "not_detected":
            _require(self.value is None, "value must be null in a fact that was not detected")
        else:
            _text("value", self.value)
        if self.kind == "env_var" and self.value is not None:
            # The message leaves the value out: it may be a secret.
            _require(
                _ENV_NAME.fullmatch(self.value),
                f"value of an env_var must be only its name ({self.file}:{self.line})",
            )

    @property
    def id(self):
        """Stable while the fact moves inside its file: it does not include the line."""
        return f"{self.kind}:{self.file}:{self.value or ''}"

    @property
    def hash(self):
        """Changes when the fact changes, not when it moves to another line."""
        return _sha256(
            json.dumps([self.kind, self.value, self.file, self.confidence], ensure_ascii=False)
        )


@dataclass(frozen=True)
class Finding:
    """The result of one check. `level` says how it was checked and `severity` how it went."""

    check: str
    severity: str
    file: str
    line: int | None
    message: str
    level: str

    def __post_init__(self):
        _text("check", self.check)
        _one_of("severity", self.severity, SEVERITIES)
        _path(self.file)
        if self.line is not None:
            _line(self.line)
        _text("message", self.message)
        _one_of("level", self.level, LEVELS)
        _require(
            not (self.level == "unverifiable" and self.severity == "ok"),
            "severity cannot be ok when level is unverifiable",
        )


@dataclass(frozen=True)
class Section:
    """A generated section of a document. `facts` maps the id of each fact used to its hash."""

    id: str
    file: str
    content_hash: str
    facts: dict[str, str]

    def __post_init__(self):
        _require(
            isinstance(self.id, str) and _SECTION_ID.fullmatch(self.id),
            f"id must be lowercase words joined by hyphens, not {self.id!r}",
        )
        _path(self.file)
        _digest("content_hash", self.content_hash)
        _require(isinstance(self.facts, dict), "facts must be an object of ids and hashes")
        for fact_id, digest in self.facts.items():
            _text("facts", fact_id)
            _digest(f"facts[{fact_id!r}]", digest)


# The key that holds the list of each type in its JSON document.
_KEYS = {Fact: "facts", Finding: "findings", Section: "sections"}


def dumps(cls, items):
    """Return the JSON document with `items`, all of them of the type `cls`."""
    items = list(items)
    _unique(cls, items)
    rows = [{"id": item.id, **asdict(item)} if cls is Fact else asdict(item) for item in items]
    document = {"schema_version": SCHEMA_VERSION, _KEYS[cls]: rows}
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def loads(cls, text):
    """Return the list of `cls` in a JSON document, or raise ContractError.

    The document may also hold the other lists of the contract; any other key is an error.
    """
    key = _KEYS[cls]
    try:
        document = json.loads(text)
    except (ValueError, RecursionError) as error:  # also numbers too long and nesting too deep
        raise ContractError(f"{key}: invalid JSON: {error}") from error
    check_schema_version(document)
    unknown = sorted(document.keys() - {"schema_version", *_KEYS.values()})
    _require(not unknown, f"the document has unknown fields {unknown}")
    rows = document.get(key)
    _require(isinstance(rows, list), f"the document needs a list in {key!r}")
    items = [_read(cls, row, f"{key}[{index}]") for index, row in enumerate(rows)]
    _unique(cls, items)
    return items


def check_schema_version(document):
    """Raise ContractError unless `document` is an object of the version this code knows."""
    _require(isinstance(document, dict), "the document must be a JSON object")
    _require("schema_version" in document, "the document has no schema_version")
    version = document["schema_version"]
    _require(
        type(version) is int and version == SCHEMA_VERSION,
        f"unknown schema_version {version!r}: this version of Docfiel supports {SCHEMA_VERSION}. "
        "Update Docfiel or generate the file again",
    )


def content_hash(text):
    """Hash of the text between the markers of a section, the same with CRLF or LF."""
    return _sha256(text.replace("\r\n", "\n"))


def exit_code(findings):
    """1 when a finding is an error, else 0. Warnings are for the report and do not fail."""
    return int(any(finding.severity == "error" for finding in findings))


def _read(cls, row, where):
    _require(isinstance(row, dict), f"{where} must be an object")
    fields = set(cls.__dataclass_fields__) | ({"id"} if cls is Fact else set())
    if row.keys() != fields:
        missing, unknown = sorted(fields - row.keys()), sorted(row.keys() - fields)
        raise ContractError(f"{where}: missing fields {missing}, unknown fields {unknown}")
    values = dict(row)
    fact_id = values.pop("id") if cls is Fact else None
    try:
        item = cls(**values)
    except ContractError as error:
        raise ContractError(f"{where}: {error}") from error
    if cls is Fact:
        _require(fact_id == item.id, f"{where}: id must be {item.id!r}")
    return item


def _unique(cls, items):
    if cls is Finding:
        return
    ids = Counter(item.id if cls is Fact else (item.file, item.id) for item in items)
    repeated = [key for key, count in ids.items() if count > 1]
    _require(not repeated, f"{_KEYS[cls]}: repeated {repeated}")


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _require(condition, message):
    if not condition:
        raise ContractError(message)


def _one_of(name, value, allowed):
    _require(value in allowed, f"{name} must be one of {', '.join(allowed)}, not {value!r}")


def _text(name, value):
    _require(isinstance(value, str) and value.strip(), f"{name} must be a text that is not empty")


def _line(value):
    _require(type(value) is int and value >= 1, f"line must be a number from 1, not {value!r}")


def _digest(name, value):
    _require(
        isinstance(value, str) and _HASH.fullmatch(value), f"{name} must be a SHA-256 in hexadecimal"
    )


def _path(value):
    """Reject what could point outside the repository, or name one file in two ways."""
    _text("file", value)
    _require(
        not any(part in ("", ".", "..") for part in value.split("/"))
        and not _WINDOWS_PATH.search(value),
        f"file must be a clean path relative to the repository, not {value!r}",
    )
