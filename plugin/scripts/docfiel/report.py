"""`run.py report`: what was verified and what was not, in Markdown.

Each finding goes to one section only. What was not measured is said to be missing, never guessed.
"""

import argparse
import re
import sys
from pathlib import Path

from docfiel.model import ContractError, Finding, loads
from docfiel.secrets import find_secrets

MAX_ATTEMPTS = 3
FOLD_FROM = 10

TEXTS = {
    "en": {
        "title": "Docfiel report",
        "pending": "Pending",
        "pending_why": "It still fails: do not trust these claims until a person corrects them.",
        "pending_none": "Nothing fails in the checks.",
        "exists": "Exists",
        "exists_why": "Checked with code: it exists in the repository. It was not executed.",
        "exists_none": "No claim was confirmed.",
        "executed": "Executed",
        "executed_why": "It was executed, and this was the result.",
        "executed_none": "Nothing was executed.",
        "unverifiable": "Not verifiable",
        "unverifiable_why": "Nothing in the repository proves it or disproves it.",
        "unverifiable_none": "Nothing.",
        "review": "To review",
        "review_why": "It is not an error, but a person should decide.",
        "secrets": "Possible secrets",
        "secrets_why": "Their values are not in the documents. If one is real, change it.",
        "omitted": "Not analyzed",
        "omitted_why": "The documents may lack what is in here.",
        "notes": "Notes",
        "notes_why": "Written by the model and not checked with code.",
        "verified": "verified claims",
        "attempts": "Correction attempts",
        "of": "of",
        "duration": "Duration",
        "usage": "Usage",
        "missing": "not recorded",
        "visual": "Images",
        "visual_yes": "reviewed with screenshots",
        "visual_no": "no visual review",
    },
    "es": {
        "title": "Reporte de Docfiel",
        "pending": "Pendiente",
        "pending_why": "Sigue fallando: no confíes en estas afirmaciones hasta que una persona las corrija.",
        "pending_none": "Ninguna comprobación falla.",
        "exists": "Existe",
        "exists_why": "Comprobado con código: existe en el repositorio. No se ejecutó.",
        "exists_none": "No se confirmó ninguna afirmación.",
        "executed": "Se ejecutó",
        "executed_why": "Se ejecutó, y este fue el resultado.",
        "executed_none": "No se ejecutó nada.",
        "unverifiable": "No verificable",
        "unverifiable_why": "Nada en el repositorio lo prueba ni lo desmiente.",
        "unverifiable_none": "Nada.",
        "review": "Por revisar",
        "review_why": "No es un error, pero debe decidirlo una persona.",
        "secrets": "Posibles secretos",
        "secrets_why": "Sus valores no están en los documentos. Si alguno es real, cámbialo.",
        "omitted": "Sin analizar",
        "omitted_why": "A los documentos les puede faltar lo que hay aquí.",
        "notes": "Notas",
        "notes_why": "Escritas por el modelo y no comprobadas con código.",
        "verified": "afirmaciones comprobadas",
        "attempts": "Intentos de corrección",
        "of": "de",
        "duration": "Duración",
        "usage": "Uso",
        "missing": "sin registrar",
        "visual": "Imágenes",
        "visual_yes": "revisadas con capturas",
        "visual_no": "sin revisión visual",
    },
}

# In a link, what is before the @ and the parameters that give access.
_URL_USER = re.compile(r"://[^\s/]{1,500}@")
_URL_SECRET = re.compile(
    r"([?&#;][\w.-]{0,40}(?:token|key|secret|pass|pwd|sig|auth|code|session)[\w.-]{0,40}=)[^\s&#)]+",
    re.IGNORECASE,
)


def render(
    findings,
    scan,
    *,
    language="en",
    attempts=None,
    seconds=None,
    usage=None,
    visual=False,
    notes=None,
):
    """The report of the findings of the checks and of those of the scan."""
    text = TEXTS[language]
    groups = {
        "pending": [],
        "exists": [],
        "executed": [],
        "unverifiable": [],
        "review": [],
    }
    for finding in findings:
        groups[_group(finding)].append(finding)
    tried = (
        text["missing"]
        if attempts is None
        else f"{attempts} {text['of']} {MAX_ATTEMPTS}"
    )
    lines = [
        f"# {text['title']}",
        "",
        f"- {text['attempts']}: {tried}",
        f"- {text['duration']}: {text['missing'] if seconds is None else _duration(seconds)}",
        f"- {text['usage']}: {_safe(usage) if usage else text['missing']}",
        f"- {text['visual']}: {text['visual_yes'] if visual else text['visual_no']}",
    ]
    for name in ("pending", "exists", "executed", "unverifiable"):
        lines += _section(text, name, groups[name])
    secrets = [finding for finding in scan if finding.check == "secrets"]
    omitted = [finding for finding in scan if finding.check != "secrets"]
    for name, found in (
        ("review", groups["review"]),
        ("secrets", secrets),
        ("omitted", omitted),
    ):
        if found:
            lines += _section(text, name, found)
    if notes and notes.strip():
        # A title in the notes must not look like a section of the report.
        body = re.sub(
            r"^(\s*)(?=#|=+\s*$|-+\s*$)",
            r"\1\\",
            _mask(notes.strip()),
            flags=re.MULTILINE,
        )
        lines += ["", f"## {text['notes']}", "", text["notes_why"], "", body]
    return "\n".join(lines) + "\n"


def main(argv):
    parser = argparse.ArgumentParser(
        prog="run.py report", description="Summarize what was verified."
    )
    parser.add_argument(
        "--findings",
        type=Path,
        action="append",
        required=True,
        help="JSON of the checks",
    )
    parser.add_argument("--scan", type=Path, help="JSON of the scan")
    parser.add_argument("--language", choices=sorted(TEXTS), default="en")
    parser.add_argument("--attempts", type=int, help="corrections that were tried")
    parser.add_argument("--seconds", type=float, help="duration of the whole run")
    parser.add_argument("--usage", help="usage that Claude Code shows")
    parser.add_argument(
        "--visual-review",
        action="store_true",
        help="the images were seen in screenshots",
    )
    parser.add_argument(
        "--notes", type=Path, help="Markdown with what else the person must know"
    )
    parser.add_argument(
        "--out", type=Path, help="file for the report (default: standard output)"
    )
    options = parser.parse_args(argv)
    try:
        findings = [finding for path in options.findings for finding in _read(path)]
        report = render(
            findings,
            _read(options.scan) if options.scan else [],
            language=options.language,
            attempts=options.attempts,
            seconds=options.seconds,
            usage=options.usage,
            visual=options.visual_review,
            notes=options.notes.read_text(encoding="utf-8") if options.notes else None,
        )
        if options.out:
            options.out.write_text(report, encoding="utf-8")
        else:
            sys.stdout.write(report)
    except (ContractError, OSError, UnicodeDecodeError) as error:
        print(f"docfiel: {error}", file=sys.stderr)
        return 2
    return 0


def _read(path):
    return loads(Finding, path.read_text(encoding="utf-8"))


def _group(finding):
    if finding.severity == "error":
        return "pending"
    if finding.level == "unverifiable":
        return "unverifiable"
    return finding.level if finding.severity == "ok" else "review"


def _section(text, name, findings):
    lines = ["", f"## {text[name]}", ""]
    if not findings:
        return [*lines, text[f"{name}_none"]]
    items = [
        f"- {_safe(finding.file)}{f':{finding.line}' if finding.line else ''} · {_safe(finding.message)}"
        for finding in findings
    ]
    lines += [text[f"{name}_why"], ""]
    if name == "exists" and len(items) >= FOLD_FROM:
        summary = f"<summary>{len(items)} {text['verified']}</summary>"
        return [*lines, "<details>", summary, "", *items, "", "</details>"]
    return lines + items


def _safe(value):
    """Text from the repository in one line, and without the Markdown or HTML that it may bring."""
    value = " ".join(_mask(value).split()).replace("`", "'")
    value = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\\[\]*])", r"\\\1", value).replace("](", "]\\(")


def _mask(value):
    """The last barrier: no message should bring a secret, and none leaves if it does."""
    for secret in find_secrets("report.md", value):
        value = value.replace(secret.value, "\u2026")
    value = _URL_USER.sub("://\u2026@", value)
    return _URL_SECRET.sub("\\1\u2026", value)


def _duration(seconds):
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest} s" if minutes else f"{rest} s"
