import os

import pytest
from docfiel.model import ContractError, Fact, Section, content_hash, loads
from docfiel.sections import MANIFEST, SectionError, parse, record, replace, write

DEV = Fact(kind="script", value="dev", file="package.json", line=5)
URL = Fact(kind="env_var", value="DATABASE_URL", file="app.py", line=2)

README = (
    "# Shop\n\nWritten by hand.\n\n"
    "<!-- docfiel:begin install -->\nOld steps.\n<!-- docfiel:end install -->\n\n"
    "  My own notes, with trailing spaces.  \n\n"
    "<!-- docfiel:begin run -->\nOld command.\n<!-- docfiel:end run -->\n"
    "Last line without a newline"
)


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "README.md").write_bytes(README.encode())
    return tmp_path


def manifest(root):
    return loads(Section, (root / MANIFEST).read_text(encoding="utf-8"))


def test_keeps_text_outside_the_markers(repo):
    write(repo, "README.md", {"install": "New steps.\n\nMore."}, {"install": [DEV], "run": []})
    expected = README.replace("Old steps.\n", "New steps.\n\nMore.\n")
    assert (repo / "README.md").read_bytes() == expected.encode()


def test_keeps_windows_newlines(repo):
    (repo / "README.md").write_bytes(README.replace("\n", "\r\n").encode())
    write(repo, "README.md", {"install": "One\nTwo\n"}, {"install": [], "run": []})
    expected = README.replace("Old steps.\n", "One\nTwo\n").replace("\n", "\r\n")
    assert (repo / "README.md").read_bytes() == expected.encode()


def test_records_the_facts_of_each_section(repo):
    record(repo, "README.md", {"install": [DEV, URL], "run": []})
    used = {DEV.id: DEV.hash, URL.id: URL.hash}
    assert manifest(repo) == [
        Section("install", "README.md", content_hash("Old steps.\n"), used),
        Section("run", "README.md", content_hash("Old command.\n"), {}),
    ]


def test_recording_a_document_keeps_the_others(repo):
    (repo / "docs").mkdir()
    (repo / "docs/api.md").write_bytes(README.encode())
    record(repo, "docs/api.md", {"install": [DEV], "run": []})
    record(repo, "README.md", {"install": [], "run": [URL]})
    write(repo, "docs/api.md", {"run": "New."}, {"run": [URL]})
    facts = {(s.file, s.id): list(s.facts) for s in manifest(repo)}
    assert facts == {
        ("README.md", "install"): [],
        ("README.md", "run"): [URL.id],
        ("docs/api.md", "install"): [DEV.id],  # its text did not change
        ("docs/api.md", "run"): [URL.id],
    }


def test_a_changed_section_needs_its_facts_again(repo):
    record(repo, "README.md", {"install": [DEV], "run": []})
    before = (repo / MANIFEST).read_bytes()
    with pytest.raises(SectionError, match="install"):
        write(repo, "README.md", {"install": "Other."}, {})
    assert (repo / "README.md").read_bytes() == README.encode()
    assert (repo / MANIFEST).read_bytes() == before


def test_a_section_that_was_removed_leaves_the_manifest(repo):
    record(repo, "README.md", {"install": [DEV], "run": []})
    (repo / "README.md").write_text("Only by hand now.\n", encoding="utf-8")
    record(repo, "README.md", {})
    assert manifest(repo) == []


BEGIN, END = "<!-- docfiel:begin a -->\n", "<!-- docfiel:end a -->\n"
OTHER_BEGIN, OTHER_END = BEGIN.replace(" a ", " b "), END.replace(" a ", " b ")


@pytest.mark.parametrize(
    "broken",
    [
        BEGIN + "text\n",
        "text\n" + END,
        BEGIN + "text\n" + OTHER_END,
        BEGIN + OTHER_BEGIN + OTHER_END + END,
        BEGIN + END + BEGIN + END,
        BEGIN + "text\n<!-- docfiel:end A! -->\n",
        BEGIN + "text\n<!-- docfiel:fin a -->\n" + END,
        BEGIN + "```\ncode that nobody closes\n" + END,
    ],
    ids=["unclosed", "unopened", "crossed", "nested", "repeated", "bad-id", "typo", "open-fence"],
)
def test_refuses_an_unclosed_marker(tmp_path, broken):
    path = tmp_path / "README.md"
    path.write_text(broken, encoding="utf-8")
    messages = []
    for action in (
        lambda: write(tmp_path, "README.md", {"a": "new"}, {"a": []}),
        lambda: record(tmp_path, "README.md", {"a": []}),
    ):
        try:
            action()
        except SectionError as error:
            messages.append(str(error))
    assert len(messages) == 2
    assert all(message.startswith("README.md:") for message in messages)
    assert path.read_text(encoding="utf-8") == broken
    assert not (tmp_path / MANIFEST).exists()


def test_an_open_code_block_cannot_make_sections_disappear(repo):
    record(repo, "README.md", {"install": [DEV], "run": []})
    before = (repo / MANIFEST).read_bytes()
    (repo / "README.md").write_text("```\nopen\n" + README, encoding="utf-8")
    with pytest.raises(SectionError, match="README.md:1:"):
        record(repo, "README.md", {})
    assert (repo / MANIFEST).read_bytes() == before


def test_a_manifest_that_cannot_be_written_stops_the_write(repo):
    (repo / ".docfiel").write_text("a file, not a folder", encoding="utf-8")
    with pytest.raises(OSError, match="docfiel"):
        write(repo, "README.md", {"install": "New."}, {"install": [], "run": []})
    assert (repo / "README.md").read_bytes() == README.encode()


def edit(root, old, new):
    path = root / "README.md"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def test_refuses_to_replace_a_section_edited_by_hand(repo):
    record(repo, "README.md", {"install": [DEV], "run": []})
    edit(repo, "Old steps.", "My own steps.")
    before = (repo / "README.md").read_bytes()
    with pytest.raises(SectionError, match="install.*by hand"):
        write(repo, "README.md", {"install": "New."}, {"install": [DEV]})
    assert (repo / "README.md").read_bytes() == before


def test_a_section_edited_by_hand_is_not_recorded_as_generated(repo):
    record(repo, "README.md", {"install": [DEV], "run": [URL]})
    edit(repo, "Old command.", "My own command.")
    write(repo, "README.md", {"install": "New."}, {"install": [DEV], "run": []})
    run = next(section for section in manifest(repo) if section.id == "run")
    assert run == Section("run", "README.md", content_hash("Old command.\n"), {URL.id: URL.hash})
    assert "My own command." in (repo / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("item", ["1. ", "- ", "10. ", "* 1) "])
def test_a_code_block_in_a_list_does_not_hide_the_sections(item):
    steps = f"{item}```bash\n{' ' * len(item)}npm i\n{' ' * len(item)}```\n\n"
    text = steps + BEGIN + END + "\n```\nmine\n```\n"
    assert [block.id for block in parse(text)] == ["a"]


def test_blames_the_new_text_when_it_is_the_broken_one():
    with pytest.raises(SectionError, match="the new text") as error:
        replace(BEGIN + "old\n" + END, {"a": "```\nopen"}, "README.md")
    assert "by hand" not in str(error.value)


def test_a_marker_shown_as_an_example_is_not_a_marker():
    example = f"```markdown\n{BEGIN}```\n\n    {END}\nUse `{BEGIN.strip()}` first.\n"
    assert parse(example) == []
    assert [block.id for block in parse(example + BEGIN + f"~~~\n{END}~~~\n" + END)] == ["a"]


@pytest.mark.parametrize("content", [END + BEGIN, OTHER_BEGIN + OTHER_END, "```\nopen", BEGIN])
def test_new_text_cannot_break_the_markers(content):
    with pytest.raises(SectionError):
        replace(BEGIN + "old\n" + END, {"a": content})


def test_refuses_a_section_that_does_not_exist():
    with pytest.raises(SectionError, match="missing"):
        replace(BEGIN + END, {"missing": "text"})


def test_an_unknown_manifest_stops_the_write(repo):
    (repo / MANIFEST).parent.mkdir()
    (repo / MANIFEST).write_text('{"schema_version": 99, "sections": []}', encoding="utf-8")
    with pytest.raises(ContractError, match="99"):
        write(repo, "README.md", {"install": "New."}, {"install": [], "run": []})
    assert (repo / "README.md").read_bytes() == README.encode()


@pytest.mark.parametrize("linked", ["README.md", ".docfiel"])
def test_does_not_write_through_a_link_that_leaves_the_repo(tmp_path, linked):
    root, outside = tmp_path / "repo", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    target = outside / "README.md"
    target.write_text(README, encoding="utf-8")
    if linked == "README.md":
        os.symlink(target, root / "README.md")
    else:
        (root / "README.md").write_text(README, encoding="utf-8")
        os.symlink(outside, root / ".docfiel")
    with pytest.raises(SectionError, match="outside"):
        write(root, "README.md", {"install": "New."}, {"install": [], "run": []})
    assert [path.name for path in outside.iterdir()] == ["README.md"]
    assert target.read_text(encoding="utf-8") == README
    assert (root / "README.md").read_text(encoding="utf-8") == README
