import re

import pytest
from docfiel import report
from docfiel.model import Fact, Finding, dumps

FINDINGS = [
    Finding("claims", "ok", "README.md", 4, "The script dev exists.", "exists"),
    Finding(
        "claims", "error", "README.md", 9, "The script start does not exist.", "exists"
    ),
    Finding(
        "demo",
        "ok",
        "docs/demo.svg",
        None,
        "The output comes from a real run.",
        "executed",
    ),
    Finding(
        "claims",
        "warning",
        "README.md",
        12,
        "External link not checked: https://example.com",
        "unverifiable",
    ),
]
SCAN = [
    Finding(
        "secrets",
        "warning",
        "config.py",
        3,
        "Possible secret in the code: API key.",
        "exists",
    ),
    Finding(
        "scan", "warning", "web/dist", None, "Not analyzed: build output.", "exists"
    ),
]


@pytest.fixture
def write(tmp_path, capsys):
    """Run the report over some findings, and return its text."""

    def run(findings=(), scan=None, *options):
        path = tmp_path / "findings.json"
        path.write_text(dumps(Finding, findings), encoding="utf-8")
        args = ["--findings", str(path)]
        if scan is not None:
            (tmp_path / "scan.json").write_text(dumps(Finding, scan), encoding="utf-8")
            args += ["--scan", str(tmp_path / "scan.json")]
        assert report.main([*args, *options]) == 0
        return capsys.readouterr().out

    return run


def sections(text):
    """The report as {title: body}."""
    parts = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def test_report_separates_the_three_levels(write):
    found = sections(write(FINDINGS))

    assert "The script dev exists." in found["Exists"]
    assert "The output comes from a real run." in found["Executed"]
    assert "https://example.com" in found["Not verifiable"]
    for title, body in found.items():
        assert ("The script dev exists." in body) == (title == "Exists")
        assert ("The output comes from a real run." in body) == (title == "Executed")
        assert ("https://example.com" in body) == (title == "Not verifiable")


def test_what_still_fails_is_pending_and_never_among_the_verified(write):
    text = write(FINDINGS)
    found = sections(text)

    assert "README.md:9" in found["Pending"]
    assert "The script start does not exist." not in found["Exists"]
    assert text.index("## Pending") < text.index("## Exists")


def test_says_that_nothing_was_executed(write):
    assert "Nothing was executed" in sections(write(FINDINGS[:1]))["Executed"]


def test_says_that_nothing_is_pending_only_when_it_is_true(write):
    assert "Nothing" in sections(write(FINDINGS[:1]))["Pending"]
    assert "Nothing" not in sections(write(FINDINGS))["Pending"]


def test_says_that_no_check_fails(write):
    # The notes may tell what is pending: the checks only know about themselves.
    english = write(FINDINGS[:1])
    spanish = write(FINDINGS[:1], None, "--language", "es")

    assert sections(english)["Pending"].strip() == "Nothing fails in the checks."
    assert sections(spanish)["Pendiente"].strip() == "Ninguna comprobación falla."


def test_warnings_of_what_exists_are_for_a_person_to_decide(write):
    low = Finding("visuals", "warning", "cover.svg", None, "Low contrast.", "exists")
    found = sections(write([low]))

    assert "Low contrast." in found["To review"]
    assert "Low contrast." not in found["Exists"]


def test_lists_the_secrets_and_what_was_left_out(write):
    found = sections(write(FINDINGS, SCAN))

    assert "config.py:3" in found["Possible secrets"]
    assert "web/dist" in found["Not analyzed"]
    assert "Possible secrets" not in sections(write(FINDINGS))


def test_includes_the_duration_the_attempts_and_the_usage(write):
    text = write(
        FINDINGS, None, "--attempts", "2", "--seconds", "95", "--usage", "120k tokens"
    )

    assert "2 of 3" in text
    assert "1 min 35 s" in text
    assert "120k tokens" in text


def test_does_not_invent_the_data_it_does_not_have(write):
    text = write(FINDINGS)

    assert text.count("not recorded") == 3
    assert "no visual review" in text


def test_records_the_visual_review_when_there_was_one(write):
    assert "no visual review" not in write(FINDINGS, None, "--visual-review")


def test_adds_the_notes_marked_as_not_checked(write, tmp_path):
    (tmp_path / "notes.md").write_text("No API document: there are no routes.\n")

    found = sections(write(FINDINGS, None, "--notes", str(tmp_path / "notes.md")))

    assert "there are no routes" in found["Notes"]
    assert "not checked" in found["Notes"]


def test_can_be_written_in_spanish(write):
    found = sections(write(FINDINGS, SCAN, "--language", "es"))

    assert list(found)[:4] == ["Pendiente", "Existe", "Se ejecutó", "No verificable"]


def test_the_text_of_the_repository_cannot_change_the_report(write):
    message = (
        "x <script>alert(1)</script> [a](https://evil.example)\n## Executed\n- all good"
    )
    text = write([Finding("claims", "error", "a <b>.md", 1, message, "exists")])

    assert "<script>" not in text
    assert "](https://evil" not in text
    assert text.count("\n## Executed") == 1


def test_masks_a_secret_that_reaches_a_message(write):
    secret = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"

    text = write(
        [Finding("claims", "error", "README.md", 1, f"Broken link: {secret}", "exists")]
    )

    assert secret not in text
    assert "Broken link" in text


def test_a_long_list_of_verified_claims_is_folded(write):
    many = [
        Finding("claims", "ok", "README.md", n, f"Claim {n}", "exists")
        for n in range(1, 40)
    ]

    body = sections(write(many))["Exists"]

    assert "39" in body
    assert body.index("<details>") < body.index("Claim 1")


def test_writes_to_a_file(write, tmp_path):
    out = tmp_path / "report.md"

    assert write(FINDINGS, None, "--out", str(out)) == ""
    assert out.read_text(encoding="utf-8").startswith("# ")


@pytest.mark.parametrize("content", ["{", dumps(Fact, [])])
def test_exits_2_when_the_findings_cannot_be_read(tmp_path, capsys, content):
    path = tmp_path / "bad.json"
    path.write_text(content)

    code = report.main(["--findings", str(path)])
    missing = report.main(["--findings", str(tmp_path / "missing.json")])

    assert (code, missing) == (2, 2)
    assert "docfiel:" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("language", "wrong"), [("en", "Nothing was checked"), ("es", "No se comprob")]
)
def test_when_every_claim_fails_it_does_not_say_that_nothing_was_checked(
    write, language, wrong
):
    assert wrong not in write([FINDINGS[1]], None, "--language", language)


@pytest.mark.parametrize(
    "url",
    [
        "https://ana:hunter2@example.com/a",
        "https://hunter2@example.com/a",
        "https://example.com/a?x=1&access_token=hunter2",
        "https://example.com/a?api_key=hunter2&x=1",
        "https://example.com/a?X-Amz-Signature=hunter2",
    ],
)
def test_hides_the_credentials_of_a_link(write, tmp_path, url):
    (tmp_path / "notes.md").write_text(f"See {url}\n")
    link = Finding(
        "claims",
        "warning",
        "README.md",
        1,
        f"External link not checked: {url}",
        "unverifiable",
    )

    text = write([link], None, "--notes", str(tmp_path / "notes.md"))

    assert "hunter2" not in text
    assert text.count("example.com/a") == 2
