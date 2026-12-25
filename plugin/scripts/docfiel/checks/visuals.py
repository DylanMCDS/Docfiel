"""Checks the local SVG images of the documents: safe, complete, accessible and readable.

An SVG comes from a model or from the repository, so it is data that nobody trusts: it is read
only inside the repository, with a size limit, and never rendered or fetched.
"""

import re
import xml.etree.ElementTree as ET
from bisect import bisect
from html.parser import HTMLParser
from pathlib import PurePosixPath
from urllib.parse import unquote

from docfiel.model import Finding

MAX_BYTES = 200_000
MIN_CONTRAST, MIN_CONTRAST_LARGE = 4.5, 3.0  # WCAG 2 AA
PAGE = {"light": "#ffffff", "dark": "#0d1117"}  # GitHub behind a transparent image

SVG = "{http://www.w3.org/2000/svg}"
HTML = "{http://www.w3.org/1999/xhtml}"
_ACTIVE = {
    "script",
    "foreignobject",
    "iframe",
    "object",
    "embed",
    "handler",
    "listener",
}
_SMIL = {"animate", "animatetransform", "animatemotion", "animatecolor", "set"}
_NOT_PAINTED = {
    "defs",
    "clippath",
    "mask",
    "pattern",
    "symbol",
    "marker",
    "title",
    "desc",
    "style",
}
_INNER = re.compile(
    r"#|data:(?:image/(?:png|jpeg|gif|webp)|font/|application/(?:x-)?font)",
    re.IGNORECASE,
)
_CSS_URL = re.compile(r"(?:url|src)\(\s*[\"']?\s*([^\"')]*)", re.IGNORECASE)
_CSS_ESCAPE = re.compile(r"\\(?:([0-9a-f]{1,6})\s?|(.)|\n)", re.IGNORECASE)
# A string, closed or not, or a comment: whichever starts first hides the other.
_CSS_OPAQUE = re.compile(
    r"\"(?:\\.|[^\"\\\n])*+\"?|'(?:\\.|[^'\\\n])*+'?|/\*.*?(?:\*/|\Z)", re.DOTALL
)

# Code and comments: whichever opens first hides what is inside of it.
_HIDDEN = re.compile(
    r"^[ \t]*(?:>[ \t]*)?(`{3,}+|~{3,}+)[^`\n]*$.*?(?:^[ \t>]*\1[`~]*[ \t]*$|\Z)"
    r"|<!--.*?(?:-->|\Z)"
    r"|(?<!`)(`{1,3})(?!`)[^`\n]++\2(?!`)",
    re.MULTILINE | re.DOTALL,
)


def check(root, docs, facts):
    """Yield one finding per problem, and one "ok" per SVG without errors."""
    themes = {}
    for doc in docs:
        text = _without_examples(
            (root / doc).read_text(encoding="utf-8", errors="replace")
        )
        for image in _images(text):
            yield from _check_use(root, doc, image, themes)
    for file in sorted(themes):
        yield from _check_file(root, file, themes[file])


def _finding(severity, file, line, message):
    return Finding("visuals", severity, file, line, message, "exists")


# --- The documents ---------------------------------------------------------------------------


def _check_use(root, doc, image, themes):
    """Check how a document uses an image, and add its files to `themes` as {file: theme}."""
    doc = doc.as_posix()
    local = [
        (theme, source, line)
        for theme, source, line in image["sources"]
        if _is_local_svg(source)
    ]
    if not local:
        return
    if not (image["alt"] or "").strip():
        yield _finding(
            "error", doc, image["line"], "The image has no alternative text (alt)."
        )
    files, missing = {}, set()
    for theme, source, line in local:
        if source in missing:
            continue
        file = _resolve(root, doc, source)
        if file is None:
            missing.add(source)
            yield _finding(
                "error",
                doc,
                line,
                f"The image is outside the repository, or its path cannot be used: {_short(source)}",
            )
        elif not _is_file(root / file):
            missing.add(source)
            yield _finding(
                "error", doc, line, f"The image does not exist: {_short(source)}"
            )
        else:
            files.setdefault(theme, file)
            themes.setdefault(file, theme)
    if not missing:
        # The plain <img> is what a browser shows when no <source> matches.
        light = files.get("light", files.get(None))
        dark = files.get("dark", files.get(None))
        if not light or not dark or light == dark:
            yield _finding(
                "error",
                doc,
                image["line"],
                "The image needs light and dark versions: a <picture> with one "
                '<source media="(prefers-color-scheme: ...)"> for each file.',
            )


def _is_local_svg(source):
    path = re.split(r"[?#]", source)[0]
    return path.lower().endswith(".svg") and not re.match(
        r"[a-z][a-z0-9+.-]*:|//", source, re.IGNORECASE
    )


def _resolve(root, doc, source):
    """The path from the root of what `doc` calls `source`, or None when it leaves the repository."""
    source = unquote(re.split(r"[?#]", source)[0])
    base = root if source.startswith("/") else root / PurePosixPath(doc).parent
    try:
        path = (
            (base / source.lstrip("/")).resolve().relative_to(root.resolve()).as_posix()
        )
    except (
        ValueError,
        OSError,
        RuntimeError,
    ):  # RuntimeError: a loop of links in Python 3.11
        return None
    return None if "\\" in path else path  # the contract has no place for a backslash


def _is_file(path):
    try:
        return path.is_file()
    except OSError:  # for example, a name that is too long
        return False


def _without_examples(text):
    """Blank the comments and the code of a Markdown text, keeping every line in its place."""

    def blank(match):
        return re.sub(r"[^\n]", " ", match[0])

    return _HIDDEN.sub(blank, text)


def _images(text):
    """The images of a document: {"alt", "line", "sources": [(theme or None, source, line)]}."""
    parser = _ImageParser()
    parser.feed(text)
    parser.close()
    images = parser.images
    breaks = [match.start() for match in re.finditer("\n", text)]
    targets = {
        match[1].lower(): match[2]
        for match in re.finditer(
            r"^ {0,3}\[([^\]\n]+)\]:\s*<?([^\s>]+)", text, re.MULTILINE
        )
    }
    for match in re.finditer(
        r"!\[([^\]\n]{0,1000})\](?:\(\s{0,9}<?([^\s)>]{1,1000}+)[^)\n]{0,1000}+\)|\[([^\]\n]{0,1000})\])?",
        text,
    ):
        source = match[2] or targets.get((match[3] or match[1]).lower())
        if source:
            line = bisect(breaks, match.start()) + 1
            images.append(
                {"alt": match[1], "line": line, "sources": [(None, source, line)]}
            )
    return images


class _ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.sources = None  # those of the open <picture>

    def set_cdata_mode(self, *args, **kwargs):
        """Do nothing: a stray <script> must not hide the rest of the document."""

    def handle_starttag(self, tag, attrs):
        attrs = {name: value or "" for name, value in attrs}
        line = self.getpos()[0]
        if tag == "picture":
            self.sources = []
        elif tag == "source" and self.sources is not None:
            scheme = re.search(
                r"prefers-color-scheme\s*:\s*(light|dark)",
                attrs.get("media", ""),
                re.IGNORECASE,
            )
            theme = scheme[1].lower() if scheme else None
            for candidate in attrs.get("srcset", "").split(","):
                if candidate.strip():
                    self.sources.append((theme, candidate.split()[0], line))
        elif tag == "img":
            sources = [
                *(self.sources or []),
                (None, attrs.get("src", "").strip(), line),
            ]
            self.images.append(
                {"alt": attrs.get("alt"), "line": line, "sources": sources}
            )

    def handle_endtag(self, tag):
        if tag == "picture":
            self.sources = None


# --- The SVG files ---------------------------------------------------------------------------


def _check_file(root, file, theme):
    size = (root / file).stat().st_size
    if size > MAX_BYTES:
        message = f"The SVG has {size:,} bytes and the limit is 200 KB ({MAX_BYTES:,})."
        yield _finding("error", file, None, message)
        return
    svg, problem, line = _parse((root / file).read_bytes())
    if problem:
        yield _finding("error", file, line, problem)
        return
    elements = list(svg.iter())
    css = "\n".join("".join(e.itertext()) for e in elements if _name(e) == "style")
    structure = _css_structure(css)
    errors = [
        *_active_content(elements),
        *_outside_resources(elements, css),
        *_motion(elements, structure),
    ]
    for message in dict.fromkeys(errors):
        yield _finding("error", file, None, message)
    for message in dict.fromkeys(_contrast(svg, structure, PAGE[theme or "light"])):
        yield _finding("warning", file, None, message)
    if not errors:
        yield _finding(
            "ok",
            file,
            None,
            f"Valid SVG of {size:,} bytes, without scripts or outside resources.",
        )


def _parse(data):
    """Return (root element, None, None) or (None, problem, line)."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "The file is not a valid SVG: it is not UTF-8.", None
    # Checked before parsing: entities can expand to gigabytes.
    if re.search(r"<!(?:DOCTYPE|ENTITY)", text, re.IGNORECASE):
        return None, "The SVG declares a DOCTYPE or entities: remove them.", None
    if re.search(r"<\?xml-stylesheet", text, re.IGNORECASE):
        return (
            None,
            "The SVG uses something outside the file: an xml-stylesheet instruction.",
            None,
        )
    try:
        svg = ET.fromstring(text)
    except ET.ParseError as error:
        return None, f"The file is not a valid SVG: {error}.", max(error.position[0], 1)
    if svg.tag != SVG + "svg":
        return (
            None,
            "The file is not a valid SVG: its root must be <svg> with the SVG namespace.",
            None,
        )
    return svg, None, None


def _active_content(elements):
    for element in elements:
        name = _name(element)
        if element.tag.startswith(HTML):
            yield f"The SVG can run a script or load a page: it has the HTML element <{name}>."
        elif name in _ACTIVE:
            yield f"The SVG can run a script or load a page: it has <{name}>."
        for key, value in element.attrib.items():
            if _local(key).startswith("on"):
                yield f"The SVG can run a script: it has the attribute {_local(key)}."
            if (
                re.sub(r"[\s\x00-\x1f]", "", value)
                .lower()
                .startswith(("javascript:", "vbscript:"))
            ):
                yield f"The SVG can run a script: {_local(key)} is a script address."


def _outside_resources(elements, css):
    for element in elements:
        for key, value in element.attrib.items():
            key, value = _local(key), value.strip()
            # The target of a link is not loaded with the image.
            is_resource = key in ("src", "base") or (
                key == "href" and _name(element) != "a"
            )
            if is_resource and value and not _INNER.match(value):
                yield f"The SVG uses something outside the file: {key}={_short(value)}"
            if "(" in value or "\\" in value:
                yield from _outside_css(value)
    yield from _outside_css(css)


def _outside_css(css):
    # Comments are read too: telling them from strings is what a disguise would exploit.
    css = _read_escapes(css)
    if re.search(r"@import", css, re.IGNORECASE):
        yield "The SVG uses something outside the file: @import in its styles."
    for match in _CSS_URL.finditer(css):
        if match[1].strip() and not _INNER.match(match[1].strip()):
            yield f"The SVG uses something outside the file: url({_short(match[1])})"
    if re.search(r"image-set\(", css, re.IGNORECASE):
        yield "The SVG uses something outside the file: image-set() in its styles."


def _motion(elements, css):
    """An animation must live inside `no-preference`, or a `reduce` block must stop it."""
    if any(_name(element) in _SMIL for element in elements):
        yield (
            "The SVG is animated with <animate> or a similar element, which prefers-reduced-motion "
            "cannot stop: use CSS animations."
        )
    styles = _css_structure(";".join(element.get("style", "") for element in elements))
    moves, stops = _animates(styles), False
    for media, _, body in _rules(css):
        media = " ".join(media)
        if "prefers-reduced-motion" not in media:
            moves = moves or _animates(body)
        elif "no-preference" not in media:
            stops = stops or bool(
                re.search(
                    r"animation[\w-]*\s*:\s*(?:none|0s|paused)", body, re.IGNORECASE
                )
            )
    if moves and not stops:
        yield (
            "The animation does not respect prefers-reduced-motion: put it inside "
            "@media (prefers-reduced-motion: no-preference)."
        )


def _animates(declarations):
    values = re.findall(
        r"(?:^|[;{\s])(?:-webkit-)?animation(?:-name)?\s*:\s*([^;}]*)",
        declarations,
        re.IGNORECASE,
    )
    return any(
        value.strip().lower().split("!")[0].strip() != "none" for value in values
    )


# --- Contrast --------------------------------------------------------------------------------


def _contrast(svg, css, page):
    """Warn about texts on a flat color. What cannot be known without rendering is left out."""
    rules = {}
    for media, selectors, body in _rules(css):
        if not media:
            declarations = _declarations(body)
            for selector in selectors.split(","):
                rules.setdefault(selector.strip(), {}).update(declarations)
    view = [
        _number(part) for part in re.split(r"[\s,]+", svg.get("viewBox", "").strip())
    ]
    size = view[2:] if len(view) == 4 and None not in view else [None, None]
    painted = []  # (box or None when unknown, color or None when it is not flat)
    pending = [(svg, {"fill": "#000", "font-size": "16"}, True)]
    while pending:
        element, inherited, known = pending.pop()
        name = _name(element)
        if name in _NOT_PAINTED:
            continue
        own = _style(element, rules)
        style = {**inherited, **{k: v for k, v in own.items() if k in _INHERITED}}
        opaque = all(
            _number(own.get(key, "1")) == 1 for key in ("opacity", "fill-opacity")
        )
        known = known and opaque and not (_HARD & own.keys())
        color = _color(style["fill"])
        if name == "text":
            x, y = _number(element.get("x", "0")), _number(element.get("y", "0"))
            if known and color and x is not None and y is not None:
                background = _background(painted, x, y, page)
                if background:
                    yield from _compare(element, color, background, style)
            continue
        if name in _SHAPES and style["fill"] != "none":
            painted.append(
                (_box(element, name, size) if known else None, color if known else None)
            )
        elif name in ("image", "use"):
            painted.append((None, None))
        pending += [(child, style, known) for child in reversed(element)]


_INHERITED = {"fill", "font-size", "font-weight"}
_HARD = {"transform", "animation", "animation-name", "display", "visibility"}
_USED = _INHERITED | _HARD | {"font", "opacity", "fill-opacity"}
_SHAPES = {"rect", "circle", "ellipse", "path", "polygon", "polyline"}


def _background(painted, x, y, page):
    for box, color in reversed(painted):
        if box is None:
            return None
        if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
            return color
    return _color(page)


def _compare(element, color, background, style):
    first, second = sorted((_luminance(color), _luminance(background)), reverse=True)
    ratio = (first + 0.05) / (second + 0.05)
    size = _number(style["font-size"]) or 0
    bold = (
        style.get("font-weight") == "bold"
        or (_number(style.get("font-weight", "")) or 0) >= 700
    )
    needed = (
        MIN_CONTRAST_LARGE if size >= 24 or (bold and size >= 18.66) else MIN_CONTRAST
    )
    if ratio < needed:
        text = _short(" ".join("".join(element.itertext()).split()))
        yield f"Low contrast in the text {text}: {ratio:.1f}, and WCAG AA asks for {needed}."


def _style(element, rules):
    """Attributes, then the rules of a tag, a class or an id, then the style attribute."""
    classes = ["." + name for name in element.get("class", "").split()]
    style = dict(element.attrib)
    for selector in ("*", _name(element), *classes, "#" + element.get("id", "")):
        style.update(rules.get(selector, {}))
    style.update(_declarations(element.get("style", "")))
    return style


def _declarations(body):
    found = {}
    for part in body.split(";"):
        key, colon, value = part.partition(":")
        if colon and key.strip().lower() in _USED:
            found[key.strip().lower()] = value.replace("!important", "").strip()
    font = re.search(r"([\d.]+)px", found.get("font", ""))
    if font:
        found.setdefault("font-size", font[1])
        if re.search(r"\b(?:bold|[789]00)\b", found["font"]):
            found.setdefault("font-weight", "700")
    return found


def _box(element, name, size):
    """The box a shape covers, or None when it takes more than reading numbers."""

    def get(key, whole=None):
        value = element.get(key, "0")
        return whole if value == "100%" else _number(value)

    if name == "rect":
        x, y, width, height = (
            get("x"),
            get("y"),
            get("width", size[0]),
            get("height", size[1]),
        )
        box = None if None in (x, y, width, height) else (x, y, x + width, y + height)
    elif name in ("circle", "ellipse"):
        x, y = get("cx"), get("cy")
        rx, ry = (get("r"), get("r")) if name == "circle" else (get("rx"), get("ry"))
        box = None if None in (x, y, rx, ry) else (x - rx, y - ry, x + rx, y + ry)
    else:
        points = element.get("points", element.get("d", ""))
        # Only absolute commands made of pairs: their points always contain the shape.
        numbers = [float(n) for n in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", points)]
        if not numbers or len(numbers) % 2 or re.search(r"[^MLCSQTZ\d\s,.-]", points):
            return None
        box = (
            min(numbers[::2]),
            min(numbers[1::2]),
            max(numbers[::2]),
            max(numbers[1::2]),
        )
    return box


def _color(value):
    """(r, g, b) from 0 to 255, or None when the color is not flat or not known."""
    value = value.strip().lower()
    value = {"white": "#fff", "black": "#000", "currentcolor": "#000"}.get(value, value)
    if match := re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", value):
        digits = match[1] if len(match[1]) == 6 else "".join(c * 2 for c in match[1])
        return tuple(int(digits[i : i + 2], 16) for i in (0, 2, 4))
    if match := re.fullmatch(
        r"rgb\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})\s*\)", value
    ):
        return tuple(min(int(part), 255) for part in match.groups())
    return None


def _luminance(color):
    red, green, blue = (
        part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4
        for part in (value / 255 for value in color)
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


# --- Small readers ---------------------------------------------------------------------------


def _rules(css):
    """Yield (list of @media conditions, selectors, body) for each rule, except keyframes."""
    outer, start = [], 0
    for match in re.finditer(r"[{};]", css):
        prelude = css[start : match.start()].strip()
        if match[0] == "{":
            outer.append(prelude)
        elif match[0] == ";":
            if outer and not outer[-1].startswith("@"):
                continue  # still inside the body of a rule
        elif outer:
            selectors = outer.pop()
            # Only the nearest conditions matter; real files nest one or two.
            around = outer[-4:]
            if not selectors.startswith("@") and not any(
                "keyframes" in at.lower() for at in around
            ):
                yield (
                    [at.lower() for at in around if at.startswith("@")],
                    selectors,
                    prelude,
                )
        start = match.end()


def _css_structure(css):
    """CSS without comments and with its strings empty, so that only its rules are left."""
    css = _CSS_OPAQUE.sub(lambda match: " " if match[0].startswith("/") else '""', css)
    return _read_escapes(css, special="_")


def _read_escapes(css, special=None):
    """Read the escapes, so that `u\\72l(` and `u\\rl(` are seen as `url(`.

    `special` replaces the escaped characters that would otherwise look like syntax.
    """

    def read(match):
        code = int(match[1], 16) if match[1] else 0
        char = match[2] or (chr(code) if 0 < code < 0xD800 else "")
        return special if special and char in ("{", "}", ";") else char

    return _CSS_ESCAPE.sub(read, css)


def _name(element):
    return _local(element.tag).lower() if isinstance(element.tag, str) else ""


def _local(name):
    return name.rpartition("}")[2]


def _number(value):
    match = re.fullmatch(r"\s*(-?(?:\d+\.?\d*|\.\d+))(?:px)?\s*", value)
    return float(match[1]) if match else None


def _short(text):
    text = " ".join(text.split())
    return repr(text if len(text) <= 60 else text[:57] + "...")
