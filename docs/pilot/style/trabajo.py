"""Ferretería, el repo piloto: piezas en varillas roscadas. Las ventas las bajan y una cruza el mínimo."""
from kit import GRAVITY, OUT, PLAIN, SOFT, Reel, ellipse, lettering, line, n, polar, svg

LIGHT = {"bg": "#f7f8fa", "ink": "#18212c", "soft": "#5a6673", "line": "#b4bec9", "shade": "#e6eaef", "accent": "#c2491d", "deep": "#9c3812"}
DARK = {"bg": "#141b22", "ink": "#eef1f4", "soft": "#9aa6b2", "line": "#46525e", "shade": "#212b35", "accent": "#f08146", "deep": "#c9602a"}
K, BASE = .34, 398  # achatamiento de la vista y altura de la tabla


def stub():
    """El trozo de varilla que asoma por el agujero de cada pieza."""
    return '<path class="r" d="M-9 3V-24H9V3A9 3 0 0 1 -9 3Z"/><path class="h" d="M-9 -3L9 -8M-9 -11L9 -16M-9 -19L9 -24"/>'


def prism(sides, r, h, turn, chamfer=7):
    """Tuerca vista desde arriba: caras al frente, bisel curvo, corona y agujero con rosca."""
    step = 360 / sides
    corner = [polar(r, turn + step * i, K) for i in range(sides)]
    top = ""
    for i in range(sides):
        (ax, ay), (bx, by) = corner[i], corner[(i + 1) % sides]
        top += (f"M{n(ax)} {n(ay - h + chamfer)}" if not i else "") + f"Q{n((ax + bx) / 2)} {n((ay + by) / 2 - h - chamfer)} {n(bx)} {n(by - h + chamfer)}"
    front = sorted((c for c in corner if c[1] >= -r * K * .35), key=lambda c: c[0])
    left, right = min(corner), max(corner)
    low = [left] + [c for c in front if c not in (left, right)] + [right]
    low = [c for i, c in enumerate(low) if i in (0, len(low) - 1) or c[1] > 0]
    sides_d = f"M{n(left[0])} {n(left[1] - h + chamfer)}" + "".join(f"L{n(x)} {n(y)}" for x, y in low) + f"V{n(right[1] - h + chamfer)}Z"
    edges = "".join(f"M{n(x)} {n(y)}V{n(y - h + chamfer)}" for x, y in low[1:-1])
    inner = r * (.8 if sides == 6 else .66)
    return (f'<path class="s" d="{sides_d}"/><path class="s" d="{top}Z"/><path class="e" d="{edges}"/>'
            f'<ellipse class="f" cy="{n(-h - .5)}" rx="{n(inner)}" ry="{n(inner * K)}"/><g transform="translate(0 {-h})">{HOLE}</g>')


HOLE = '<ellipse class="d" rx="17" ry="6"/>' + stub()


def disc(r, h, knurl=False, crown=0):
    a = f"M{-r} {-h}V0A{r} {n(r * K)} 0 0 0 {r} 0V{-h}"
    ticks = "".join(f"M{n(x)} {n(y - 3)}V{n(y - h + 4)}" for x, y in (polar(r, d, K) for d in range(12, 170, 12))) if knurl else ""
    more = f'<ellipse class="e" cy="{-h}" rx="{crown}" ry="{n(crown * K)}"/>' if crown else ""
    return f'<path class="s" d="{a}Z"/><ellipse class="f" cy="{-h}" rx="{r}" ry="{n(r * K)}"/><path class="e" d="{ticks}"/>{more}<g transform="translate(0 {-h})">{HOLE}</g>'


KINDS = {  # dibujo, alto, cuántas caben, cuántas quedan
    "hex": (prism(6, 43, 38, 12), 38, 6, 5),
    "washer": (disc(41, 9), 10, 21, 16),
    "knurled": (disc(38, 34, True, 28), 35, 6, 4),
    "square": (prism(4, 45, 36, 24, 5), 37, 6, 3),
    "flange": (disc(44, 9) + f'<g transform="translate(0 -9)">{prism(6, 32, 26, 20, 5)}</g>', 36, 6, 3),
    "low": (prism(6, 43, 38, 12), 38, 6, 2),
}


def draw(t):
    reel, end, back = Reel(14), 14, 11.2
    out, sold = "", []
    ghost = [polar(43, 12 + 60 * i, K) for i in range(6)]
    # Orden de las ventas: siempre la de arriba; la última varilla, a ritmo constante.
    for c, (kind, (_, h, full, left)) in enumerate(KINDS.items()):
        gone = full - left
        for i in range(gone):
            start = {"low": 1 + i * 1.15, "washer": 2.2 + i * .18}.get(kind, 1.3 + c * .55 + i * 1.5)
            sold.append((c, full - 1 - i, start))
    when = {(c, level): s for c, level, s in sold}
    for c, (kind, (_, h, full, left)) in enumerate(KINDS.items()):
        x = 604 + c * 100
        rod = f"M{x - 9} {BASE}V104Q{x} 92 {x + 9} 104V{BASE}Z"
        turns = "".join(f"M{x - 9} {y}l18 -5" for y in range(118, BASE - 6, 8))
        out += f'<path class="r" d="{rod}"/><path class="h" d="{turns}"/>'
        ghosts, stack = "", ""
        for level in range(full):
            y = BASE - level * h
            piece = f'<use href="#{kind}" x="{x}" y="{y}"/>'
            if level < left:
                stack += piece
                if kind == "low":
                    stack += f'<g class="{reel.show(5.3 + level * .12, back - .1, .3)}"><use href="#hot" x="{x}" y="{y}"/></g>'
                continue
            s = when[c, level]
            drop = back + .35 + (level - left) * (.07 if kind == "washer" else .24) + c * .06
            move = reel.move((0, "transform:none;opacity:1"), (s, "transform:none;opacity:1", SOFT), (s + .5, "transform:translateY(-64px);opacity:1"), (s + .75, "transform:translateY(-84px);opacity:0"),
                             (drop, "transform:translateY(-190px);opacity:0", GRAVITY), (drop + .12, "transform:translateY(-172px);opacity:1", GRAVITY), (drop + .45, "transform:none;opacity:1", OUT),
                             (drop + .54, "transform:translateY(-7px)", GRAVITY), (drop + .63, "transform:none;opacity:1"), (end, "transform:none;opacity:1"))
            stack += f'<g class="{move}" opacity="0">{piece}</g>'
            if kind == "low":
                (lx, ly), (rx, ry) = min(ghost), max(ghost)
                top = [(gx, gy - h) for gx, gy in ghost]
                d = line([(x + gx, y + gy) for gx, gy in top], True) + f"M{n(x + lx)} {n(y + ly - h)}V{n(y + ly)}M{n(x + rx)} {n(y + ry - h)}V{n(y + ry)}"
                ghosts += f'<path class="{reel.show(5.6 + level * .16, back, .3)}" d="{d}"/>'
        out += stack + f'<g stroke="{t["accent"]}" stroke-dasharray="6 5" stroke-width="2.5">{ghosts}</g>'
    board = f'<path class="s" d="M560 {BASE - 20}H1148L1168 {BASE + 20}V{BASE + 34}H540V{BASE + 20}Z"/><path class="f" d="M560 {BASE - 20}H1148L1168 {BASE + 20}H540Z"/>'
    css = (f".s,.f,.d,.r,.e,.h{{stroke:{t['ink']};stroke-width:2.5;stroke-linejoin:round;fill:none}}.s{{fill:{t['shade']}}}.f{{fill:{t['bg']}}}.d{{fill:{t['line']};stroke-width:2}}"
           f".r{{fill:{t['bg']};stroke:{t['soft']};stroke-width:2}}.h{{stroke:{t['soft']};stroke-width:1.5}}.e{{stroke-width:2}}"
           f"#hot .s{{fill:{t['deep']};stroke:{t['bg']}}}#hot .f{{fill:{t['accent']};stroke:{t['bg']}}}#hot .e{{stroke:{t['bg']}}}")
    defs = "".join(f'<g id="{k}">{v[0]}</g>' for k, v in KINDS.items()) + f'<g id="hot">{KINDS["low"][0]}</g>'
    minimum = f'<path d="M536 296H1172" fill="none" stroke="{t["soft"]}" stroke-width="2" stroke-dasharray="26 6 4 6"/>'
    body = (f'{minimum}<g fill="none">{board}{out}</g>' + lettering("Ferretería", 67, 354, 50, 7, t["ink"], PLAIN, 22)
            + f'<text x="64" y="424" class="p" fill="{t["soft"]}">Control de inventario</text>')
    return svg("Ferretería, control de inventario", "Seis varillas roscadas con tuercas y arandelas que bajan con cada venta. La última queda por debajo de la línea del mínimo: lo que resta toma color y lo que hay que pedir aparece punteado.", t, reel, body, css=css, defs=defs)
