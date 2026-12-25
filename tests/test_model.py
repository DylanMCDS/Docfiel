import json
from dataclasses import replace
from pathlib import Path

import pytest
from docfiel.model import (
    ContractError,
    Fact,
    Finding,
    Section,
    check_schema_version,
    content_hash,
    dumps,
    exit_code,
    loads,
)

FIXTURES = Path(__file__).parent / "fixtures" / "contract"
EXAMPLES = [(Fact, "facts.json"), (Finding, "findings.json"), (Section, "manifest.json")]

FACT = Fact(kind="script", value="dev", file="web/package.json", line=5)
FINDING = Finding(
    check="claims", severity="error", file="README.md", line=3, message="Missing.", level="exists"
)
SECTION = Section(id="install", file="README.md", content_hash="a" * 64, facts={FACT.id: FACT.hash})


def example(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def error_of(call):
    """The message of the ContractError that `call` raises, or None when it raises nothing."""
    try:
        call()
    except ContractError as error:
        return str(error)
    return None


def test_fact_round_trips_through_json():
    facts = [
        FACT,
        Fact(kind="route", value="GET /año/{id}", file="app/main.py", line=1),
        Fact(kind="framework", value=None, file="go.mod", line=1, confidence="not_detected"),
    ]

    assert loads(Fact, dumps(Fact, facts)) == facts


@pytest.mark.parametrize("item", [FINDING, replace(FINDING, line=None), SECTION])
def test_findings_and_sections_round_trip_through_json(item):
    assert loads(type(item), dumps(type(item), [item])) == [item]


@pytest.mark.parametrize(("cls", "name"), EXAMPLES)
def test_the_examples_follow_the_contract(cls, name):
    items = loads(cls, example(name))

    assert items
    assert json.loads(dumps(cls, items)) == json.loads(example(name))


def test_the_example_manifest_matches_the_example_facts():
    facts = {fact.id: fact.hash for fact in loads(Fact, example("facts.json"))}
    sections = loads(Section, example("manifest.json"))

    assert sections
    for section in sections:
        assert section.facts.items() <= facts.items()


@pytest.mark.parametrize(("cls", "name"), EXAMPLES)
@pytest.mark.parametrize("version", [2, 0, "1", True, None])
def test_rejects_an_unknown_schema_version(cls, name, version):
    document = json.loads(example(name))
    document["schema_version"] = version

    message = error_of(lambda: loads(cls, json.dumps(document)))

    assert message is not None
    assert repr(version) in message
    assert "supports 1" in message


def test_rejects_a_missing_schema_version():
    message = error_of(lambda: check_schema_version({"language": "en"}))

    assert message is not None
    assert "schema_version" in message


@pytest.mark.parametrize("confidence", ["detected", "not_detected"])
@pytest.mark.parametrize(
    ("field", "value"), [("file", ""), ("file", None), ("line", None), ("line", 0), ("line", True)]
)
def test_a_fact_needs_file_and_line(confidence, field, value):
    fields = {"kind": "script", "file": "package.json", "line": 5, "confidence": confidence}
    fields["value"] = "dev" if confidence == "detected" else None
    fields[field] = value

    message = error_of(lambda: Fact(**fields))

    assert message is not None
    assert field in message


@pytest.mark.parametrize("file", ["/etc/passwd", "../other/a.py", "a/../../b", "./a.py", "a//b"])
def test_rejects_paths_that_are_not_clean_and_relative(file):
    for item in (FACT, FINDING, SECTION):
        message = error_of(lambda item=item: replace(item, file=file))
        assert message is not None
        assert "file" in message


def test_what_was_not_detected_has_no_value():
    assert error_of(lambda: replace(FACT, confidence="not_detected")) is not None
    assert error_of(lambda: replace(FACT, value=None)) is not None
    assert error_of(lambda: replace(FACT, value="")) is not None


def test_an_environment_variable_carries_only_its_name():
    message = error_of(lambda: Fact(kind="env_var", value="API_KEY=hunter2", file="a.py", line=1))

    assert message is not None
    assert "hunter2" not in message


@pytest.mark.parametrize(
    ("item", "field"),
    [
        (FACT, "kind"),
        (FACT, "confidence"),
        (FINDING, "severity"),
        (FINDING, "level"),
        (SECTION, "content_hash"),
    ],
)
def test_rejects_a_value_outside_the_vocabulary(item, field):
    message = error_of(lambda: replace(item, **{field: "other"}))

    assert message is not None
    assert field in message


def test_the_same_script_in_two_packages_has_two_ids():
    assert FACT.id != replace(FACT, file="api/package.json").id


def test_moving_a_fact_to_another_line_keeps_its_id_and_hash():
    moved = replace(FACT, line=90)

    assert (moved.id, moved.hash) == (FACT.id, FACT.hash)
    assert replace(FACT, value="build").hash != FACT.hash


def test_what_cannot_be_verified_is_never_ok():
    assert error_of(lambda: replace(FINDING, severity="ok", level="unverifiable")) is not None
    assert replace(FINDING, severity="warning", level="unverifiable").level == "unverifiable"


def test_only_errors_make_the_exit_code_1():
    ok, warning = (replace(FINDING, severity=severity) for severity in ("ok", "warning"))

    assert exit_code([ok, warning, FINDING]) == 1
    assert exit_code([ok, warning]) == 0
    assert exit_code([]) == 0


@pytest.mark.parametrize("identifier", ["", "Install", "a b", "x --> y", "../x"])
def test_a_section_id_is_safe_inside_a_marker(identifier):
    message = error_of(lambda: replace(SECTION, id=identifier))

    assert message is not None
    assert "id" in message


def test_the_content_hash_ignores_the_line_ending_style():
    assert content_hash("a\r\nb\r\n") == content_hash("a\nb\n")
    assert content_hash("a\nb\n") != content_hash("a\nc\n")


def test_rejects_malformed_documents_with_a_contract_error():
    fact = json.loads(example("facts.json"))["facts"][0]
    bad = [
        "{not json",
        "[]",
        '{"schema_version": 1}',
        '{"schema_version": 1, "facts": {}}',
        json.dumps({"schema_version": 1, "facts": ["text"]}),
        json.dumps({"schema_version": 1, "facts": [{**fact, "extra": 1}]}),
        json.dumps({"schema_version": 1, "facts": [{k: fact[k] for k in fact if k != "line"}]}),
        json.dumps({"schema_version": 1, "facts": [{**fact, "id": "other"}]}),
        json.dumps({"schema_version": 1, "facts": [{**fact, "kind": ["script"]}]}),
        json.dumps({"schema_version": 1, "facts": [fact, fact]}),
    ]

    assert [text for text in bad if error_of(lambda text=text: loads(Fact, text)) is None] == []


def test_does_not_write_the_same_fact_twice():
    message = error_of(lambda: dumps(Fact, [FACT, replace(FACT, line=9)]))

    assert message is not None
    assert FACT.id in message


def test_rejects_an_unknown_field_in_the_root():
    message = error_of(lambda: loads(Fact, '{"schema_version": 1, "facts": [], "bogus": 1}'))

    assert message is not None
    assert "bogus" in message


def test_a_document_can_hold_several_lists_of_the_contract():
    both = json.loads(dumps(Fact, [FACT])) | json.loads(dumps(Finding, [FINDING]))

    assert loads(Fact, json.dumps(both)) == [FACT]
    assert loads(Finding, json.dumps(both)) == [FINDING]


@pytest.mark.parametrize(
    "text",
    ["[" * 100_000, '{"schema_version": ' + "1" * 5_000 + ', "facts": []}'],
    ids=["too deep", "number too long"],
)
def test_a_hostile_document_raises_a_contract_error(text):
    raised = None

    try:
        loads(Fact, text)
    except (ValueError, RecursionError) as error:
        raised = type(error)

    assert raised is ContractError


@pytest.mark.parametrize("file", ["C:/Windows/x", "c:x", "..\\..\\etc", "a\\b.py"])
def test_rejects_windows_paths(file):
    assert error_of(lambda: replace(FACT, file=file)) is not None
