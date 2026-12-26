"""Dibuja los ejemplos de tono de DOC-019. Uso: python3 build.py"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).parent
AVATAR = Path(__file__).resolve().parents[1] / "usports" / "avatar3d" / "avatar.json"
SANS = 'system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'

# Un ciclo por pieza: cambio, reposo largo y regreso. El dibujo sin animación es el estado final.
RULE = "*{animation-delay:calc(var(--d,0s) - var(--t,0s))!important}"
SHOW = "@keyframes show{0%{opacity:0}5%,91%{opacity:1}97%,100%{opacity:0}}"


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def svg(title, desc, css, motion, t, body, h=480):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<style>{css}
@media (prefers-reduced-motion:no-preference){{{motion}{RULE}}}</style>
<rect width="1200" height="{h}" rx="12" fill="{t['bg']}"/>
{body}
</svg>
"""


def tecnico(t):
    """Biblioteca ficticia: un barrido recorre el log y las tres líneas que coinciden pasan al otro lado."""
    rnd = random.Random(4)
    out, moving, kept = [], [], 0
    for i in range(14):
        y, x, spans = 58 + i * 28, 176, [(64, 112), (124, 160)]
        while x < 440:
            w = rnd.choice((28, 44, 70, 104))
            spans.append((x, min(x + w, 500)))
            x += w + 14
        line = lambda dx, y: "".join(f"M{p + dx} {y}H{q + dx}" for p, q in spans)
        out.append(f'<path d="{line(0, y)}" stroke="{t["line"]}" stroke-width="3"/>')
        if i in (3, 8, 11):
            ky, d = 58 + kept * 28, f"--d:{.4 + (i + 1) * .2:.1f}s"
            out.append(f'<path class="hit" style="{d}" d="{line(0, y)}M36 {y}H48" stroke="{t["ink"]}" stroke-width="3"/>')
            moving.append(f'<g class="go" style="{d};--y:{y - ky}px"><path d="{line(556, ky)}" stroke="{t["ink"]}" stroke-width="3"/><path d="M592 {ky}H604" stroke="{t["accent"]}" stroke-width="4"/></g>')
            kept += 1
    css = f".n{{font:500 80px {MONO};letter-spacing:-2px}}.p{{font:400 44px {SANS}}}"
    motion = (".hit{animation:show 10s linear infinite both}.go{animation:go 10s cubic-bezier(.5,0,.2,1) infinite both}.scan{animation:scan 10s linear infinite both}" + SHOW +
              "@keyframes go{0%{transform:translate(-556px,var(--y));opacity:0}3%{transform:translate(-556px,var(--y));opacity:1}10%{transform:translate(-556px,0)}18%,91%{transform:none;opacity:1}97%,100%{transform:none;opacity:0}}"
              "@keyframes scan{0%,3%{transform:none;opacity:0}4%{opacity:1}32%{opacity:1}34%,100%{transform:translateY(420px);opacity:0}}")
    return svg("tamiz", "Un barrido recorre las catorce líneas de un registro. Las tres que coinciden se encienden y pasan al otro lado, solas.", css, motion, t,
               f'<g fill="none">{"".join(out)}{"".join(moving)}<path class="scan" opacity="0" d="M36 30H528" stroke="{t["accent"]}" stroke-width="3"/></g>'
               f'<text x="616" y="358" class="n" fill="{t["ink"]}">tamiz</text><text x="620" y="422" class="p" fill="{t["soft"]}">Las líneas que importan</text>')


def trabajo(t):
    """Ferretería: cada columna es una pieza vista desde arriba; las ventas la bajan y una cruza el mínimo."""
    hexa = lambda r, k=0: "M" + "L".join(f"{n(r * math.cos((a + k) * math.pi / 3))} {n(r * math.sin((a + k) * math.pi / 3))}" for a in range(6)) + "Z"
    defs = {
        "nut": f'<path d="{hexa(33)}"/><circle r="26" stroke-width="1.5"/><circle r="13"/><path d="M0 -18A18 18 0 1 1 -18 0" stroke-width="1.5"/>',
        "washer": '<circle r="30"/><circle r="13"/>',
        "phillips": '<circle r="30"/><circle r="22" stroke-width="1.5"/><path d="M-4 -14H4V-4H14V4H4V14H-4V4H-14V-4H-4Z"/>',
        "allen": f'<circle r="30"/><circle r="25" stroke-width="1.5"/><path d="{hexa(14, .5)}"/>',
        "slot": '<circle r="30"/><path d="M-29 -4H29M-29 4H29"/>',
    }
    stock, order = (("nut", 5), ("washer", 4), ("phillips", 5), ("allen", 4), ("slot", 3), ("washer", 4), ("nut", 1)), 0
    out = []
    for c, (kind, count) in enumerate(stock):
        x, low = 604 + c * 86, c == 6
        for r in range(5):
            at = f'transform="translate({x} {382 - r * 70})"'
            if r < count:
                out.append(f'<use href="#{kind}" {at}/>')
                if low:
                    out.append(f'<g class="late" style="--d:4.6s"><g {at} stroke="{t["bg"]}"><path d="{hexa(33)}" fill="{t["accent"]}" stroke="{t["accent"]}"/><circle r="13"/><path d="M0 -18A18 18 0 1 1 -18 0" stroke-width="1.5"/></g></g>')
            else:
                d = (.6 + (4 - r) * .95) if low else (1 + ((c * 3 + r * 2) % 7) * .5)
                out.append(f'<g class="sold" style="--d:{d:.2f}s" opacity="0"><use href="#{kind}" {at}/></g>')
                if low:
                    out.append(f'<g class="late" style="--d:{4.8 + r * .15:.2f}s"><path {at} d="{hexa(33)}" stroke="{t["accent"]}" stroke-dasharray="6 5"/></g>')
    css = f".n{{font:600 88px {SANS};letter-spacing:-3px}}.p{{font:400 44px {SANS};letter-spacing:-.4px}}"
    motion = (".sold{animation:sold 12s ease-in infinite both}.late{animation:show 12s ease-out infinite both}" + SHOW.replace("91%", "78%").replace("97%", "83%") +
              "@keyframes sold{0%{opacity:1;transform:none}5%{opacity:0;transform:translateX(26px)}82%{opacity:0;transform:translateY(-40px)}88%,100%{opacity:1;transform:none}}")
    return svg("Ferretería, control de inventario", "Columnas de tuercas, arandelas y tornillos vistos desde arriba que bajan con cada venta. La última cruza la línea del mínimo: lo que queda toma color y lo que hay que pedir aparece punteado.", css, motion, t,
               f'<defs>{"".join(f"""<g id="{k}">{v}</g>""" for k, v in defs.items())}</defs>'
               f'<text x="64" y="352" class="n" fill="{t["ink"]}">Ferretería</text><text x="66" y="414" class="p" fill="{t["soft"]}">Control de inventario</text>'
               f'<g fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linejoin="round">{"".join(out)}</g>'
               f'<g fill="none" stroke="{t["soft"]}" stroke-width="2"><path stroke-dasharray="26 6 4 6" d="M548 347H1164"/><path d="M564 419H1160" stroke="{t["line"]}"/></g>')


def personal(t):
    """Huerto ficticio: el mismo tomate semana a semana, con raíz, tutor y fruto, dibujado a mano."""
    rnd = random.Random(5)
    j = lambda v, a: v + rnd.uniform(-a, a)
    ground = 372
    soil = f"M64 {ground}" + "".join(f"Q{x + 45} {n(j(ground, 6))} {x + 90} {n(j(ground, 2))}" for x in range(64, 1100, 90))

    def leaf(x, y, ang, size):
        """Hoja con nervio: dos curvas de vientre distinto y una vena."""
        c, s = math.cos(ang), math.sin(ang)
        p = lambda u, v: f"{n(x + size * (u * c - v * s))} {n(y + size * (u * s + v * c))}"
        return f"M{p(0, 0)}C{p(.15, -.42)} {p(.68, -.44)} {p(1, 0)}C{p(.72, .3)} {p(.25, .34)} {p(0, 0)}M{p(.12, 0)}Q{p(.45, -.08)} {p(.76, -.02)}"

    body = []
    for i, (x, h) in enumerate(((112, 0), (276, 40), (446, 84), (630, 122), (836, 196), (1050, 270))):
        d = f"--d:{.4 + i * .5:.1f}s"
        if not h:
            body.append(f'<path class="late" style="{d}" d="M{x - 12} 410c2 -11 18 -13 24 -1c-4 11 -20 12 -24 1zM{x - 5} 407q5 -4 10 0"/>')
            continue
        lean = (10, -12, 14, -12, 10)[i - 1]
        stem = lambda u: (x + lean * math.sin(u * math.pi) * (1 - u * .3), ground - h * u)
        top = stem(1)
        mid = stem(.5)
        d_stem = f"M{x} {ground}Q{n(2 * mid[0] - x / 2 - top[0] / 2)} {n(ground - h / 2)} {n(top[0])} {n(top[1])}"
        leaves, count = [], 1 + round(h / 42)
        for q in range(count):
            u = .3 + .66 * q / max(count - 1, 1)
            side = 1 if q % 2 else -1
            size = (30 + h * .13) * (1.1 - .45 * u)
            ang = -.45 - .4 * u
            leaves.append(leaf(*stem(u), ang if side > 0 else math.pi - ang, size))
        leaves.append(leaf(*top, -1.2 if i % 2 else -1.9, 24 + h * .05))
        roots = "".join(f"M{x} {ground}q{n(s * h * .05 + 1)} {n(10 + h * .06)} {n(s * (8 + h * .13))} {n(16 + h * k)}" for s, k in ((-1, .13), (.15, .2), (1, .11)))
        fruit = ""
        if i >= 4:
            for q, (u, s, r) in enumerate(((.3, 1, 15), (.52, -1, 17), (.7, 1, 14)) if i == 5 else ((.42, 1, 11),)):
                sx, sy = stem(u)
                fx, fy = sx + s * (22 + r), sy + 20
                hang = f"M{n(sx)} {n(sy)}Q{n(fx)} {n(sy - 8)} {n(fx)} {n(fy - r)}"
                calyx = f"M{n(fx)} {n(fy - r)}l-8 5M{n(fx)} {n(fy - r)}l8 5M{n(fx)} {n(fy - r)}v8"
                ball = f'cx="{n(fx)}" cy="{n(fy)}" r="{r}"'
                ripe = f'<circle class="late" style="--d:{4.2 + q * .5:.1f}s" {ball} fill="{t["accent"]}" stroke="{t["accent"]}"/>' if i == 5 else ""
                fruit += f'<path d="{hang}"/><circle {ball} fill="{t["bg"]}"/>{ripe}<path d="{calyx}"/>'
        stake = f'<path d="M{x + 15} {ground + 10}L{x + 12} {n(ground - h * .93)}" stroke="{t["line"]}"/>' if i >= 4 else ""
        body.append(f'<path class="late" style="{d}" d="{roots}" stroke="{t["line"]}"/>{stake}'
                    f'<g class="grow" style="{d};transform-origin:{x}px {ground}px"><g class="sway" style="transform-origin:{x}px {ground}px"><path d="{d_stem}"/><path d="{"".join(leaves)}" stroke-width="2.5"/>{fruit}</g></g>')
    css = f".n{{font:500 88px {SANS};letter-spacing:-2px}}.p{{font:400 44px {SANS}}}"
    motion = (".late{animation:show 12s ease-out infinite both}.grow{animation:grow 12s cubic-bezier(.3,.9,.3,1) infinite both}.sway{animation:sway 4s ease-in-out infinite alternate both}" + SHOW.replace("91%", "74%").replace("97%", "79%") +
              "@keyframes grow{0%{transform:scale(0);opacity:0}2%{opacity:1}14%,74%{transform:none;opacity:1}79%{transform:none;opacity:0}80%,100%{transform:scale(0);opacity:0}}@keyframes sway{from{transform:rotate(-.9deg)}to{transform:rotate(1.1deg)}}")
    return svg("Huerto", "Un tomate dibujado a mano crece semana a semana sobre una línea de tierra: semilla, brote, tutor y fruto. Los frutos maduran y son lo único con color.", css, motion, t,
               f'<text x="64" y="132" class="n" fill="{t["ink"]}">Huerto</text><text x="66" y="196" class="p" fill="{t["soft"]}">Qué sembré y cuándo cosecho</text>'
               f'<g fill="none" stroke="{t["ink"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">{"".join(body)}<path d="{soil}" stroke="{t["soft"]}"/></g>')


def expresivo(t):
    """USports: la cancha en perspectiva; el QR del centro se eleva y el avatar real bota el balón."""
    av = json.loads(AVATAR.read_text())

    def at(mx, mz):
        """De metros en la cancha (28 x 15) a la pantalla."""
        z = 1 + (15 - mz) / 12.5
        return 600 + (mx - 14) * 38.5 / z, 20 + 372 / z

    def line(points, close=False):
        return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in (at(*p) for p in points)) + ("Z" if close else "")
    arc = lambda cx, cz, r, a, b: [(cx + r * math.cos(math.radians(k)), cz + r * math.sin(math.radians(k))) for k in range(a, b + 1, 6)]
    court = line(((0, 0), (28, 0), (28, 15), (0, 15)), True) + line(((14, 0), (14, 15)))
    for flip in (lambda q: q, lambda q: (28 - q[0], q[1])):
        for pts in (((0, 5.05), (5.8, 5.05), (5.8, 9.95), (0, 9.95)), arc(5.8, 7.5, 1.8, -90, 90),
                    [(0, .9), *arc(1.575, 7.5, 6.75, -78, 78), (0, 14.1)], arc(1.575, 7.5, .5, 0, 360)):
            court += line([flip(p) for p in pts])
    ring = line(arc(14, 7.5, 3.4, 0, 354), True)
    # Un mosaico con aspecto de QR, tendido en el suelo: no codifica nada.
    rnd, c = random.Random(7), 4.4 / 21
    cell = lambda x, y, w=1, h=1: line(((11.8 + x * c, 5.3 + y * c), (11.8 + (x + w) * c, 5.3 + y * c), (11.8 + (x + w) * c, 5.3 + (y + h) * c), (11.8 + x * c, 5.3 + (y + h) * c)), True)
    eyes = "".join(cell(x, y, 7, 7) + cell(x + 1, y + 1, 5, 5) + cell(x + 2, y + 2, 3, 3) for x, y in ((0, 0), (14, 0), (0, 14)))
    free = [(x, y) for y in range(21) for x in range(21) if not ((x < 8 and y < 8) or (x > 12 and y < 8) or (x < 8 and y > 12)) and rnd.random() < .45]
    rows = {}
    for x, y in free:
        rows.setdefault(y // 3, []).append(cell(x, y, .9, .9))
    floor = "".join("".join(v) for v in rows.values())
    lift = "".join(f'<path class="lift" style="--d:{.9 + (6 - k) * .16:.2f}s" d="{"".join(v)}" opacity="0"/>' for k, v in rows.items())
    k, frames = .44, av["frames"]
    order = [*range(len(frames)), *range(len(frames) - 2, 0, -1)]
    figure = css_f = ""
    hidden = ' visibility="hidden"'
    for f, layers in enumerate(frames):
        stops = "".join(f"{i * 100 / len(order):.0f}%{{visibility:{'visible' if v == f else 'hidden'}}}" for i, v in enumerate(order))
        css_f += f".f{f}{{animation:f{f} .8s step-end infinite both}}@keyframes f{f}{{{stops}100%{{visibility:{'visible' if f == 0 else 'hidden'}}}}}"
        paths = "".join(f'<path fill="{col}" stroke="{col}" d="{d}"/>' for col, d in layers)
        figure += f'<g class="f{f}"{hidden if f else ""}>{paths}</g>'
    cx, cy = at(14, 7.5)
    top = cy + 10 - 535 * k
    css = f".n{{font:700 88px {SANS};letter-spacing:-3px}}.p{{font:400 44px {SANS}}}"
    motion = (".lift{animation:lift 12s ease-in infinite both}.rise{animation:rise 12s cubic-bezier(.3,.7,.2,1) infinite both}.ring{stroke-dasharray:1;animation:ring 12s ease-in-out infinite both}" +
              f"@keyframes lift{{0%{{transform:none;opacity:0}}1%{{opacity:1}}20%,100%{{transform:translateY(-190px);opacity:0}}}}@keyframes rise{{0%{{transform:scaleY(0)}}12%,91%{{transform:none}}97%,100%{{transform:scaleY(0)}}}}"
              "@keyframes ring{0%{stroke-dashoffset:1;opacity:0}1%{opacity:1}10%,91%{stroke-dashoffset:0;opacity:1}97%,100%{stroke-dashoffset:0;opacity:0}}" + css_f)
    return svg("USports", "Una cancha de baloncesto a línea fina. Los módulos del código QR pintado en el centro se elevan y de ellos sale el avatar de quien lo escaneó, botando el balón.", css, motion, t,
               f'<defs><clipPath id="c"><rect class="rise" style="--d:1.8s;transform-origin:600px {n(cy + 14)}px" x="440" y="0" width="320" height="{n(cy + 14)}"/></clipPath></defs>'
               f'<g fill="none" stroke="{t["soft"]}" stroke-width="2.5" stroke-linejoin="round"><path d="{court}"/><path d="{ring}"/></g>'
               f'<path d="{ring}" fill="{t["bg"]}"/><path d="{floor}{eyes}" fill="{t["line"]}" fill-rule="evenodd"/>'
               f'<path class="ring" pathLength="1" d="{ring}" fill="none" stroke="{t["accent"]}" stroke-width="4"/>'
               f'<g fill="{t["accent"]}">{lift}</g>'
               f'<g clip-path="url(#c)"><g transform="translate({n(cx - 224 * k)} {n(top)}) scale({k / 10})" stroke-width="5">{figure}</g></g>'
               f'<text x="64" y="484" class="n" fill="{t["ink"]}">USports</text><text x="1136" y="482" text-anchor="end" class="p" fill="{t["soft"]}">Escanea y juega</text>', 528)


PIECES = {
    "tecnico": (tecnico, {"bg": "#fafafa", "ink": "#1b1f24", "soft": "#57606a", "line": "#d0d5da", "accent": "#0b7a75"},
                {"bg": "#12161b", "ink": "#e8ebee", "soft": "#9aa4ae", "line": "#333b44", "accent": "#3fb8af"}),
    "trabajo": (trabajo, {"bg": "#f7f8fa", "ink": "#18212c", "soft": "#5a6673", "line": "#b4bec9", "accent": "#c2491d"},
                {"bg": "#141b22", "ink": "#eef1f4", "soft": "#9aa6b2", "line": "#46525e", "accent": "#f08146"}),
    "personal": (personal, {"bg": "#f6f7f3", "ink": "#2d3a30", "soft": "#5f6b61", "line": "#c3cbc2", "accent": "#c8382c"},
                 {"bg": "#161c18", "ink": "#e6ebe4", "soft": "#9ba79c", "line": "#3c473f", "accent": "#ee6a5b"}),
    "expresivo": (expresivo, {"bg": "#f4f5f6", "ink": "#0b0d10", "soft": "#5c6570", "line": "#c9d0d6", "accent": "#ff5a1f"},
                  {"bg": "#0f1216", "ink": "#f4f1ea", "soft": "#a3aab3", "line": "#39414d", "accent": "#ff5a1f"}),
}

if __name__ == "__main__":
    for name, (draw, *themes) in PIECES.items():
        for theme, tokens in zip(("light", "dark"), themes):
            (HERE / f"{name}-{theme}.svg").write_text(draw(tokens), encoding="utf-8")
