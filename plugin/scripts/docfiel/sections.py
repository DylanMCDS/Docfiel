"""Tell the generated sections of a document from what a person wrote, and record their facts.

A section is the text between two lines of its own:

    <!-- docfiel:begin install -->
    <!-- docfiel:end install -->

Only that text is ever replaced. If any marker is broken, nothing is written: what belongs to
the person could not be told apart.
"""

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from docfiel.model import (
    SCHEMA_VERSION,
    ContractError,
    Fact,
    Section,
    check_schema_version,
    content_hash,
    dumps,
    loads,
)
from docfiel.workspace import WorkspaceError, _git

MANIFEST = ".docfiel/manifest.json"
CONFIG = ".docfiel/config.json"
LANGUAGES = ("en", "es")

# Four spaces or more make a code block in Markdown, so those lines are only examples.
_MARKER = re.compile(r"\ufeff? {0,3}<!-- docfiel:(begin|end) ([a-z0-9]+(?:-[a-z0-9]+)*) -->\s*")
_ALMOST_MARKER = re.compile(r"\ufeff? {0,3}<!--\s*/?docfiel\b", re.IGNORECASE)
# A code block may open on the line of a list item, and then it closes with more indentation.
_FENCE = re.compile(r" {0,3}((?:(?:[-*+]|[0-9]{1,9}[.)]) {1,4}){0,3})(`{3,}|~{3,})(.*)", re.DOTALL)
_FENCE_END = re.compile(r"( *)(`{3,}|~{3,})\s*")


class SectionError(ValueError):
    """The sections of a document cannot be read or written safely."""


@dataclass(frozen=True)
class Block:
    """A section inside a text: `text[start:end]` is what lies between its marker lines."""

    id: str
    start: int
    end: int
    content: str


def parse(text, name="document"):
    """Return the sections of a Markdown text in order, or raise SectionError."""
    blocks = {}
    opened = None  # (id, line number, start of the content)
    fence = None
    fence_line = hidden = 0
    in_list = False
    position = 0
    for number, line in enumerate(text.split("\n"), 1):
        start, position = position, position + len(line) + 1

        if fence:
            end = _FENCE_END.fullmatch(line)
            if end and end[2].startswith(fence) and (in_list or len(end[1]) <= 3):
                fence, hidden = None, 0
            elif _MARKER.fullmatch(line):
                hidden += 1
            continue
        mark = _FENCE.fullmatch(line)
        if mark and not (mark[2][0] == "`" and "`" in mark[3]):
            in_list, fence, fence_line = bool(mark[1]), mark[2], number
            continue

        marker = _MARKER.fullmatch(line)
        if marker is None:
            if _ALMOST_MARKER.match(line):
                raise _broken(name, number, "a marker must be '<!-- docfiel:begin ID -->' or end")
            continue
        kind, section = marker.groups()
        if kind == "begin":
            if opened:
                raise _broken(name, number, f"'{section}' begins inside '{opened[0]}'")
            if section in blocks:
                raise _broken(name, number, f"section '{section}' is repeated")
            opened = (section, number, position)
        elif opened is None or opened[0] != section:
            raise _broken(name, number, f"section '{section}' ends but it is not open")
        else:
            blocks[section] = Block(section, opened[2], start, text[opened[2] : start])
            opened = None
    if fence and hidden:
        raise _broken(name, fence_line, "this code block is never closed and hides markers")
    if opened:
        raise _broken(name, opened[1], f"section '{opened[0]}' has no end marker")
    return list(blocks.values())


def replace(text, contents, name="document"):
    """Return `text` with new `contents` ({section id: Markdown}) and everything else as it was."""
    blocks = parse(text, name)
    _known(contents, blocks, name)
    pieces, position, expected = [], 0, []
    for block in blocks:
        content = block.content
        if block.id in contents:
            newline = "\r\n" if text[: block.start].endswith("\r\n") else "\n"
            content = contents[block.id].replace("\r\n", "\n")
            if content and not content.endswith("\n"):
                content += "\n"
            content = content.replace("\n", newline)
        pieces += [text[position : block.start], content]
        position = block.end
        expected.append((block.id, content))
    result = "".join([*pieces, text[position:]])
    try:
        intact = [(block.id, block.content) for block in parse(result, name)] == expected
    except SectionError:
        intact = False
    if not intact:
        changed = ", ".join(sorted(contents))
        raise SectionError(
            f"{name}: the new text of {changed} has a marker or a code block that is never closed. "
            "Nothing was written"
        )
    return result


def record(root, file, facts):
    """Save in the manifest the sections of `file` and the facts each one was written from.

    `facts` maps section ids to the `Fact` objects used, which may be none. A section can be left
    out only if the manifest already has it with the same text.
    """
    text = _read(_inside(root, file))
    _save(root, _manifest(root, file, text, facts))


def write(root, file, contents, facts):
    """Replace sections of `file` and record them. Everything is checked before writing.

    A section whose text is not the recorded one was edited by hand. Replacing it is refused, and
    while it is not replaced its old record stays, so the edit can still be noticed.
    """
    path = _inside(root, file)
    before = _read(path)
    known = {section.id: section for section in _saved(root) if section.file == file}
    edited = {
        block.id
        for block in parse(before, file)
        if block.id in known and known[block.id].content_hash != content_hash(block.content)
    }
    lost = sorted(edited & set(contents))
    if lost:
        raise SectionError(f"{file}: section {', '.join(lost)} was edited by hand; not replaced")
    text = replace(before, contents, file)
    sections = [
        known[section.id] if section.file == file and section.id in edited else section
        for section in _manifest(root, file, text, {**dict.fromkeys(edited, ()), **facts})
    ]
    _inside(root, MANIFEST).parent.mkdir(exist_ok=True)
    _replace_file(path, text)
    _save(root, sections)


def _manifest(root, file, text, facts):
    """The sections of the whole manifest once those of `file` are the ones in `text`."""
    saved = _saved(root)
    known = {section.id: section for section in saved if section.file == file}
    blocks = parse(text, file)
    _known(facts, blocks, file)
    sections = [section for section in saved if section.file != file]
    for block in blocks:
        digest = content_hash(block.content)
        if block.id in facts:
            used = {fact.id: fact.hash for fact in facts[block.id]}
            sections.append(Section(block.id, file, digest, used))
        elif block.id in known and known[block.id].content_hash == digest:
            sections.append(known[block.id])
        else:
            raise SectionError(f"{file}: say which facts section '{block.id}' was written from")
    return sorted(sections, key=lambda section: section.file)  # keeps the order inside a file


def _saved(root):
    path = _inside(root, MANIFEST)
    return loads(Section, _read(path)) if path.exists() else []


def _broken(name, number, problem):
    return SectionError(f"{name}:{number}: {problem}. Fix the markers by hand and try again")


def _known(ids, blocks, name):
    unknown = sorted(set(ids) - {block.id for block in blocks})
    if unknown:
        raise SectionError(f"{name}: there is no section {', '.join(unknown)}")


def _save(root, sections):
    path = _inside(root, MANIFEST)
    path.parent.mkdir(exist_ok=True)
    _replace_file(path, dumps(Section, sections))


def _inside(root, file):
    root = Path(root).resolve()
    path = (root / file).resolve()
    if not path.is_relative_to(root):
        raise SectionError(f"{file} is outside the repository")
    return path


def _read(path):
    # Bytes, because reading as text would change the newlines of the person.
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        raise SectionError(f"{path.name} is not UTF-8") from error


def _replace_file(path, text):
    """Write the file at once: an interrupted write must not leave half a document."""
    data = text.encode("utf-8")
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".docfiel-")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


# The command


def status(root):
    """The language chosen for the repository, and which sections a person has edited."""
    found = {}
    for section in _saved(root):
        path = _inside(root, section.file)
        blocks = parse(_read(path), section.file) if path.exists() else []
        current = {block.id: content_hash(block.content) for block in blocks}
        state = "intact" if current.get(section.id) == section.content_hash else "edited"
        state = state if section.id in current else "removed"
        found.setdefault(section.file, {})[section.id] = state
    return {"language": _config(root).get("language"), "sections": found}


def record_all(root, uses, facts):
    """Record the sections of several documents. `uses` is {file: {section id: [fact id]}}.

    Refuses to record over a section that a person had edited in the last commit.
    """
    known = {fact.id: fact for fact in facts}
    chosen = {}
    for file, by_section in uses.items():
        unknown = sorted({fact for ids in by_section.values() for fact in ids} - known.keys())
        if unknown:
            raise SectionError(f"{file}: the scan has no fact {', '.join(unknown)}")
        chosen[file] = {name: [known[i] for i in ids] for name, ids in by_section.items()}
    # Every document is checked before the manifest changes.
    edited = {}
    for file, by_section in chosen.items():
        text = _read(_inside(root, file))
        edited[file] = _edited_by_hand(root, file, text)
        _manifest(root, file, text, {**dict.fromkeys(edited[file], ()), **by_section})
    for file, by_section in chosen.items():
        text = _read(_inside(root, file))
        entries = _manifest(root, file, text, {**dict.fromkeys(edited[file], ()), **by_section})
        # While nobody replaces it, the old record stays, so the edit can still be noticed.
        entries = [edited[file].get(s.id, s) if s.file == file else s for s in entries]
        _save(root, entries)
    return {"recorded": {file: list(by_section) for file, by_section in uses.items()}}


def _edited_by_hand(root, file, text):
    """The sections that differ from their record in the last commit, as {id: record}."""
    manifest, before = _committed(root, MANIFEST), _committed(root, file)
    if manifest is None or before is None:
        return {}
    saved = {s.id: s for s in loads(Section, manifest) if s.file == file}
    hashes = {block.id: content_hash(block.content) for block in parse(before, file)}
    now = {block.id: content_hash(block.content) for block in parse(text, file)}
    edited = {i: s for i, s in saved.items() if hashes.get(i, s.content_hash) != s.content_hash}
    lost = sorted(i for i in edited if now.get(i) != hashes[i])
    if lost:
        raise SectionError(
            f"{file}: section {', '.join(lost)} was edited by hand; put back the text of the last commit"
        )
    return edited


def _committed(root, file):
    """The text of a file in the last commit, or None when it is not there."""
    try:
        text = _git(root, "show", f"HEAD:./{file}", strip=False)
    except WorkspaceError:
        return None
    return text.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def set_language(root, language):
    config = {**_config(root), "language": language}
    path = _inside(root, CONFIG)
    path.parent.mkdir(exist_ok=True)
    _replace_file(path, json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    return {"language": language}


def _config(root):
    path = _inside(root, CONFIG)
    if not path.exists():
        return {"schema_version": SCHEMA_VERSION}
    try:
        config = json.loads(_read(path))
    except (ValueError, RecursionError) as error:
        raise SectionError(f"{CONFIG} is not valid JSON") from error
    check_schema_version(config)
    return config


def _uses(path):
    """Read {file: {section id: [fact id]}}."""
    try:
        uses = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, RecursionError) as error:
        raise SectionError(f"{path} is not valid JSON") from error
    valid = isinstance(uses, dict) and all(
        isinstance(by_section, dict)
        and all(isinstance(i, list) and all(isinstance(f, str) for f in i) for i in by_section.values())
        for by_section in uses.values()
    )
    if not valid:
        raise SectionError(f'{path} must be {{"README.md": {{"section": ["fact id"]}}}}')
    return uses


def main(argv):
    parser = argparse.ArgumentParser(
        prog="run.py sections", description="Record the generated sections and the language."
    )
    actions = parser.add_subparsers(dest="action", required=True)
    helps = {
        "status": "language of the repository, and sections edited by hand",
        "language": "remember the language of the documents",
        "record": "save in the manifest the facts of each section",
    }
    for name, text in helps.items():
        action = actions.add_parser(name, help=text)
        action.add_argument("--root", type=Path, default=Path("."), help="worktree")
        if name == "language":
            action.add_argument("language", choices=LANGUAGES)
        if name == "record":
            action.add_argument("--scan", type=Path, required=True, help="JSON of the scan")
            action.add_argument(
                "--uses", type=Path, required=True, help="JSON {file: {section: [fact id]}}"
            )
    options = parser.parse_args(argv)
    try:
        if options.action == "status":
            result = status(options.root)
        elif options.action == "language":
            result = set_language(options.root, options.language)
        else:
            facts = loads(Fact, options.scan.read_text(encoding="utf-8"))
            result = record_all(options.root, _uses(options.uses), facts)
    except (SectionError, ContractError, OSError, UnicodeDecodeError) as error:
        print(f"docfiel: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
