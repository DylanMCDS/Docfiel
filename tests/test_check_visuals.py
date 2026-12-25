import shutil
import time
from pathlib import Path

import pytest
from docfiel.checks.visuals import MAX_BYTES, check

FIXTURES = Path(__file__).parent / "fixtures" / "visuals"
VALID = (FIXTURES / "cover-light.svg").read_text(encoding="utf-8")
README = (FIXTURES / "README.md").read_text(encoding="utf-8")


@pytest.fixture
def root(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    return tmp_path


def run(root, readme=None):
    if readme is not None:
        (root / "README.md").write_text(readme, encoding="utf-8")
    return list(check(root, [Path("README.md")], []))


def problems(root, readme=None, severity="error"):
    return [(f.file, f.message) for f in run(root, readme) if f.severity == severity]


def with_svg(root, svg):
    """The errors when the light cover is `svg`, given as text or bytes."""
    data = svg if isinstance(svg, bytes) else svg.encode()
    (root / "cover-light.svg").write_bytes(data)
    found = problems(root)
    assert {file for file, _ in found} <= {"cover-light.svg"}
    return " ".join(message for _, message in found)


def inside(extra):
    return VALID.replace("</svg>", extra + "</svg>")


def test_accepts_a_valid_cover(root):
    found = run(root)

    assert [(f.file, f.severity, f.level) for f in found] == [
        ("cover-dark.svg", "ok", "exists"),
        ("cover-light.svg", "ok", "exists"),
    ]


@pytest.mark.parametrize(
    "extra",
    [
        "<script>alert(1)</script>",
        '<rect width="1" height="1" onclick="alert(1)"/>',
        '<a href=" javascript:alert(1)"><text>x</text></a>',
        "<foreignObject><p>x</p></foreignObject>",
        '<h:iframe xmlns:h="http://www.w3.org/1999/xhtml"/>',
    ],
)
def test_rejects_a_script_inside_the_svg(root, extra):
    assert "script" in with_svg(root, inside(extra))


@pytest.mark.parametrize(
    "extra",
    [
        '<image href="https://example.com/a.png"/>',
        '<image xmlns:x="http://www.w3.org/1999/xlink" x:href="//example.com/a.png"/>',
        '<use href="other.svg#a"/>',
        '<image href="data:image/svg+xml;base64,PHN2Zy8+"/>',
        '<rect fill="url(https://example.com/a.svg#g)"/>',
        "<rect style=\"fill: url( 'http://example.com/a' )\"/>",
        "<style>@import 'https://example.com/a.css';</style>",
        "<style>@font-face { src: url(//example.com/f.woff2) }</style>",
        r"<style>.a { fill: u\72l(https://example.com/a) }</style>",
        "<style>.a { background: image-set('https://example.com/a.png' 1x) }</style>",
    ],
)
def test_rejects_remote_resources(root, extra):
    assert "outside the file" in with_svg(root, inside(extra))


def test_rejects_a_remote_stylesheet_instruction(root):
    svg = '<?xml-stylesheet href="https://example.com/a.css"?>' + VALID

    assert "outside the file" in with_svg(root, svg)


@pytest.mark.parametrize(
    "extra",
    [
        '<image href="data:image/png;base64,iVBORw0KGgo="/>',
        '<use href="#g"/>',
        "<style>/* https://example.com */ .a { fill: url(#g) }</style>",
        '<a href="https://example.com"><path d="M0 0"/></a>',
    ],
)
def test_accepts_resources_inside_the_file(root, extra):
    assert with_svg(root, inside(extra)) == ""


@pytest.mark.parametrize(
    "svg",
    [
        "<svg",
        "",
        "<svg xmlns='http://www.w3.org/2000/svg'><g></svg>",
        b"\xff\xfe<\x00",
        "<html/>",
    ],
)
def test_rejects_what_is_not_a_valid_svg(root, svg):
    assert "not a valid SVG" in with_svg(root, svg)


def test_rejects_a_document_type_before_parsing_it(root):
    bomb = '<!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]>' + VALID

    assert "DOCTYPE" in with_svg(root, bomb)


def test_rejects_an_svg_that_is_too_large(root):
    padding = "<!--" + "a" * MAX_BYTES + "-->"

    assert "200 KB" in with_svg(root, inside(padding))


def test_survives_very_deep_nesting(root):
    deep = "<g>" * 20_000 + "</g>" * 20_000

    with_svg(root, inside(deep))
    with_svg(root, inside("<style>" + "@media a{" * 15_000 + "}" * 15_000 + "</style>"))


@pytest.mark.parametrize(
    "readme",
    [
        "![Cover](cover-light.svg)\n",
        '<img alt="Cover" src="./cover-light.svg">\n',
        '<picture><img alt="Cover" src="cover-light.svg"></picture>\n',
        (
            '<picture><source media="(prefers-color-scheme: dark)" srcset="cover-light.svg">'
            '<img alt="Cover" src="cover-light.svg"></picture>\n'
        ),
        "![Cover][c]\n\n[c]: cover-light.svg\n",
    ],
)
def test_requires_light_and_dark_versions(root, readme):
    [(file, message)] = problems(root, readme)

    assert file == "README.md"
    assert "light and dark" in message


def test_reports_a_version_that_does_not_exist(root):
    (root / "cover-dark.svg").unlink()

    [finding] = [f for f in run(root) if f.severity == "error"]

    assert (finding.file, finding.line) == ("README.md", 4)
    assert "cover-dark.svg" in finding.message


@pytest.mark.parametrize("alt", ["", 'alt=""', 'alt="  "', "alt"])
def test_requires_alternative_text(root, alt):
    readme = README.replace(
        'alt="A ball crosses the court and becomes the word Demo"', alt
    )

    [(file, message)] = problems(root, readme)

    assert file == "README.md"
    assert "alternative text" in message


MOVING = "<style>.b { animation: spin 2s infinite } @keyframes spin { to { opacity: 0 } }</style>"


@pytest.mark.parametrize(
    "extra",
    [
        MOVING,
        '<path style="animation: spin 2s infinite"/>',
        "<circle r='1'><animate attributeName='r' to='9' dur='1s'/></circle>",
        "<style>@media (min-width: 1px) { .b { animation-name: spin } }</style>",
        MOVING
        + "<style>@media (prefers-reduced-motion: reduce) { .b { fill: red } }</style>",
    ],
)
def test_requires_reduced_motion_when_animated(root, extra):
    assert "prefers-reduced-motion" in with_svg(root, inside(extra))


@pytest.mark.parametrize(
    "extra",
    [
        MOVING
        + "<style>@media (prefers-reduced-motion: reduce) { * { animation: none !important } }</style>",
        "<style>.b { animation: none }</style>",
        "<style>/* .b { animation: spin 1s } */</style>",
    ],
)
def test_accepts_motion_that_stops(root, extra):
    assert with_svg(root, inside(extra)) == ""


@pytest.mark.parametrize(
    "extra",
    [
        '<text x="80" y="400" fill="#999">x</text>',
        '<g fill="#999"><text x="80" y="400">x</text></g>',
        '<text x="80" y="400" style="fill: rgb(153, 153, 153)">x</text>',
        '<style>.pale { fill: #999999 }</style><text class="pale" x="80" y="400">x</text>',
        '<rect x="50" y="350" width="200" height="90" fill="#222"/><text x="80" y="400">x</text>',
    ],
)
def test_warns_about_low_contrast_on_a_flat_background(root, extra):
    assert with_svg(root, inside(extra)) == ""
    [(file, message)] = problems(root, severity="warning")

    assert file == "cover-light.svg"
    assert "contrast" in message
    assert "4.5" in message


@pytest.mark.parametrize(
    "extra",
    [
        '<text x="80" y="400" fill="#595959">x</text>',
        '<text x="80" y="400" fill="#888" font-size="40">x</text>',
        '<rect x="50" y="350" width="200" height="90" fill="url(#g)"/><text x="80" y="400" fill="#999">x</text>',
        '<text x="80" y="400" fill="#999" transform="rotate(9)">x</text>',
        '<defs><text x="80" y="400" fill="#999">x</text></defs>',
    ],
)
def test_does_not_warn_when_contrast_is_enough_or_unknown(root, extra):
    assert with_svg(root, inside(extra)) == ""
    assert problems(root, severity="warning") == []


def test_without_a_background_it_measures_against_the_theme_of_the_page(root):
    for name in ("cover-light.svg", "cover-dark.svg"):
        (root / name).write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><text x="1" y="5">x</text></svg>'
        )

    assert [file for file, _ in problems(root, severity="warning")] == [
        "cover-dark.svg"
    ]


@pytest.mark.parametrize(
    "readme",
    [
        "```html\n<img src='missing.svg'>\n```\n",
        "`![a](missing.svg)`\n",
        "<!-- ![a](missing.svg) -->\n",
        "![Build](https://example.com/badge.svg)\n",
        "![Screen](screen.png)\n",
    ],
)
def test_ignores_examples_and_images_that_are_not_local_svgs(root, readme):
    assert run(root, readme) == []


def test_a_script_tag_does_not_hide_the_images_after_it(root):
    assert problems(root, "<script>\n\n![Cover](cover-light.svg)\n") != []


def test_does_not_read_outside_the_repository(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    (tmp_path / "secret.svg").write_text(VALID)
    (root / "link.svg").symlink_to(tmp_path / "secret.svg")

    for source in ("../secret.svg", "link.svg"):
        found = run(root, f'<img alt="x" src="{source}">\n')
        assert [f.severity for f in found if "outside the repository" in f.message] == [
            "error"
        ]
        assert [f for f in found if f.severity == "ok"] == []


def test_finds_images_relative_to_the_document(root):
    (root / "docs").mkdir()
    (root / "docs" / "guide.md").write_text(README.replace("cover-", "../cover-"))
    (root / "docs" / "root.md").write_text(README.replace("cover-", "/cover-"))

    found = list(check(root, [Path("docs/guide.md"), Path("docs/root.md")], []))

    assert [(f.file, f.severity) for f in found] == [
        ("cover-dark.svg", "ok"),
        ("cover-light.svg", "ok"),
    ]


def test_reports_a_missing_file_once_per_image(root):
    (root / "cover-light.svg").unlink()

    assert len(problems(root)) == 1


HOSTILE = {
    "rules by elements": "<style>" + "a{b:c}" * 15_000 + "</style>" + "<g/>" * 20_000,
    "open image-set": "<style>" + "image-set(" * 19_000 + "</style>",
    "open comments": "<style>" + "/* " * 60_000 + "</style>",
}


@pytest.mark.parametrize("extra", HOSTILE.values(), ids=HOSTILE)
def test_a_hostile_svg_does_not_block_the_check(root, extra):
    """Each one took from 3 to 37 seconds with a quadratic reader, and now takes a fraction."""
    start = time.process_time()

    with_svg(root, inside(extra))

    assert time.process_time() - start < 2


@pytest.mark.parametrize(
    "extra",
    [
        r"<style>.a { fill: u\rl(https://example.com/a) }</style>",
        r"<style>@\import 'https://example.com/a.css';</style>",
        r'<rect fill="u\rl(https://example.com/a)"/>',
        '<style>.a { content: "/*" } @import "https://example.com/a.css"; .c { content: "*/" }</style>',
        '<style><g/>@import "https://example.com/a.css";</style>',
        '<style>.a { background: image-set("other.png" 1x) }</style>',
        '<style>.a { background: src("https://example.com/a.png") }</style>',
    ],
)
def test_rejects_disguised_remote_resources(root, extra):
    assert "outside the file" in with_svg(root, inside(extra))


def test_a_string_cannot_hide_an_animation(root):
    hidden = '<style>.a { content: "/*" } .b { animation: spin 1s } .c { content: "*/" }</style>'

    assert "prefers-reduced-motion" in with_svg(root, inside(hidden))


@pytest.mark.parametrize(
    "source", ["a" * 300 + ".svg", "loop.svg", "a%00b.svg", "a%5Cb.svg"]
)
def test_a_strange_file_is_a_finding_and_not_a_crash(root, source):
    (root / "loop.svg").symlink_to(root / "loop.svg")
    (root / "a\\b.svg").write_text(VALID)

    found = problems(root, f'<img alt="x" src="{source}">\n')

    assert [file for file, _ in found] == ["README.md"]


def test_many_properties_on_many_elements_do_not_block_the_check(root):
    properties = "".join(f"p{number}:0;" for number in range(12_000))
    start = time.process_time()

    with_svg(root, inside("<style>*{" + properties + "}</style>" + "<g/>" * 20_000))

    assert time.process_time() - start < 2


@pytest.mark.parametrize(
    "element",
    [
        'img srcset="https://example.com/a 1x"',
        'video poster="https://example.com/a"',
        "p",
    ],
)
def test_rejects_html_elements_inside_the_svg(root, element):
    extra = f'<{element} xmlns="http://www.w3.org/1999/xhtml"/>'

    assert "HTML" in with_svg(root, inside(extra))


@pytest.mark.parametrize(
    "before",
    [
        "<!-- draft\nFENCE\n-->\n",
        "FENCE\n<!--\nFENCE\n",
        "Write `<!--` first.\n",
        "~~~\nFENCE\n~~~\n",
    ],
)
def test_code_and_comments_do_not_hide_what_follows(root, before):
    text = before.replace("FENCE", "`" * 3) + '\n<img alt="x" src="nope.svg">\n'

    assert len(problems(root, text)) == 1


@pytest.mark.parametrize(
    "before",
    [
        "- a\n\n      FENCEbash\n      x\n\nText\n",
        "1. a\n   - b\n\n     FENCE\n     x\n",
        "\ufeffFENCE\nx\nFENCE\n",
    ],
)
def test_an_indented_open_fence_does_not_hide_images(root, before):
    text = before.replace("FENCE", "`" * 3) + '\n<img alt="x" src="nope.svg">\n'

    assert len(problems(root, text)) == 1


def test_never_shows_the_credentials_of_an_outside_resource(root):
    text = with_svg(
        root, inside('<use href="https://ana:hunter2@example.com/a?token=hunter2"/>')
    )

    assert "outside the file" in text
    assert "hunter2" not in text
