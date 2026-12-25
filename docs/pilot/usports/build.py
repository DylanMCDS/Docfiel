"""Genera las portadas piloto de USports (spike DOC-003).

Uso: python3 build.py CARPETA_CON_LOS_TTF
Los TTF (Big Shoulders Display y Manrope, OFL 1.1) salen de worker/usports/assets de USports.
Necesita fontTools, solo para convertir el texto en trazos; los SVG no dependen de nada.
"""
import itertools
import json
import math
import random
import sys
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).parent
W, H = 1200, 560

THEMES = {
    # Tokens de web/src/app/globals.css: la cancha de noche.
    "dark": {"bg": "#0B0D10", "surface": "#15181D", "line": "#262B33", "court": "#FFD7A8", "text": "#F4F1EA", "text2": "#B4B9C0",
                 "accent": "#FF5A1F", "seam": "#0B0D10", "glow": "#FFD7A8", "jersey": "#F4F1EA", "jersey2": "#C9C4BA", "shorts": "#39414D",
                 "number": "#0B0D10", "dim": "#2B313A"},
    # USports no tiene tema claro: la misma cancha de día, concreto y pintura blanca.
    "light": {"bg": "#DFE5EA", "surface": "#CDD5DC", "line": "#B9C3CC", "court": "#FFFFFF", "text": "#0B0D10", "text2": "#39414D",
                  "accent": "#FF5A1F", "seam": "#0B0D10", "glow": "#FFFFFF", "jersey": "#15181D", "jersey2": "#39414D", "shorts": "#5C6570",
                  "number": "#F4F1EA", "dim": "#BCC6CF"},
}


class Face:
    def __init__(self, path, wght):
        self.font = instantiateVariableFont(TTFont(path), {"wght": wght})
        self.glyphs, self.cmap = self.font.getGlyphSet(), self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm

    def width(self, text, size, track=0):
        return sum(self.glyphs[self.cmap[ord(c)]].width for c in text) * size / self.upm + track * (len(text) - 1)

    def path(self, text, x, y, size, track=0):
        pen, k = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), size / self.upm
        for c in text:
            g = self.glyphs[self.cmap[ord(c)]]
            g.draw(TransformPen(pen, Transform(k, 0, 0, -k, x, y)))
            x += g.width * k + track
        return pen.getCommands()

    def fit(self, text, width):
        return width / self.width(text, 1)


def svg(title, desc, css, body, t, defs=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<style>@media (prefers-reduced-motion:no-preference){{{css}}}</style>
<defs><clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>{defs}</defs>
<g clip-path="url(#card)"><rect width="{W}" height="{H}" fill="{t['bg']}"/>
{body}
</g></svg>
"""


def ball(r, t):
    k = r / 10
    return (f'<circle r="{r}" fill="{t["accent"]}"/><g transform="scale({k})" fill="none" stroke="{t["seam"]}" stroke-width="1.3">'
            '<path d="M-10 0H10M0-10V10M-7-7C-4-4-4 4-7 7M7-7C4-4 4 4 7 7"/></g>')


def foco(t, dark, big, body):
    """El revelado del check-in: puntos de pose -> escaneo -> avatar que bota el balón."""
    J = {"head": (900, 116), "neck": (900, 168), "ls": (848, 194), "rs": (952, 194), "le": (806, 262), "lh": (826, 326), "re": (1000, 252),
             "rh": (1032, 312), "lp": (872, 318), "rp": (928, 318), "lk": (838, 402), "rk": (958, 398), "la": (850, 490), "ra": (964, 490)}
    seg = lambda *n: "M" + "L".join(f"{J[a][0]} {J[a][1]}" for a in n)
    skin, skin2 = "#A8643C", "#C98352"
    limb = lambda d, w: (f'<path d="{d}" stroke="{skin}" stroke-width="{w}"/>'
                         f'<path d="{d}" stroke="{skin2}" stroke-width="{w * .36:.1f}" transform="translate(-{w * .17:.1f} -1)"/>')
    num = big.path("7", 900 - big.width("7", 92) / 2, 276, 92)
    shoe = lambda x, s: (f'<path d="M{x - 17} 482H{x + 14}Q{x + 18} 494 {x + s * 16 + 18} 500Q{x + s * 16 + 22} 512 {x + s * 16 + 12} 512'
                         f'H{x - 20}Q{x - 24} 496 {x - 17} 482Z" fill="{t["jersey"]}"/><path d="M{x - 21} 508H{x + s * 16 + 18}" stroke="{t["accent"]}" stroke-width="6"/>')
    arm = f'<g class="arm"><g fill="none" stroke-linecap="round" stroke-linejoin="round">{limb(seg("re", "rh"), 25)}</g></g>'
    avatar = f"""<g fill="none" stroke-linecap="round" stroke-linejoin="round">{limb(seg("lp", "lk", "la"), 38)}{limb(seg("rp", "rk", "ra"), 38)}{limb(seg("ls", "le", "lh"), 27)}{limb(seg("rs", "re"), 29)}{limb("M900 150V180", 30)}</g>
{arm}{shoe(850, -.6)}{shoe(964, .4)}
<path d="M858 300H942L984 390Q962 404 932 398L900 340L868 398Q836 404 814 390Z" fill="{t['shorts']}"/>
<path d="M942 300L984 390L968 397L932 300ZM858 300L814 390L830 397L868 300Z" fill="{t['accent']}"/>
<path d="M872 172Q900 200 928 172L962 180Q952 222 956 316Q900 330 844 316Q848 222 838 180Z" fill="{t['jersey']}"/>
<path d="M928 172L962 180Q952 222 956 316Q944 320 930 322Q934 230 928 172Z" fill="{t['jersey2']}"/>
<path d="M872 172Q900 200 928 172" fill="none" stroke="{t['accent']}" stroke-width="7"/>
<path d="{num}" fill="{t['number']}"/>
<rect x="866" y="74" width="68" height="84" rx="33" fill="{skin}"/><path d="M872 118Q870 82 896 80Q880 96 882 130Q874 128 872 118Z" fill="{skin2}"/>
<path d="M863 112Q858 66 900 64Q942 66 937 112Q930 96 900 95Q870 96 863 112Z" fill="#1E1512"/>
<path d="M864 106Q900 90 936 106V96Q900 80 864 96Z" fill="{t['accent']}"/>
<g fill="#1E1512"><circle cx="887" cy="121" r="4.5"/><circle cx="913" cy="121" r="4.5"/></g><path d="M889 140Q900 148 911 140" fill="none" stroke="#1E1512" stroke-width="4" stroke-linecap="round"/>"""
    bones = "".join(seg(*b) for b in [("head", "neck"), ("ls", "neck", "rs"), ("ls", "le", "lh"), ("rs", "re", "rh"), ("ls", "lp", "rp", "rs"), ("lp", "lk", "la"), ("rp", "rk", "ra")])
    ink = t["glow"] if dark else t["text"]
    pose = f'<path d="{bones}" fill="none" stroke="{ink}" stroke-width="4" opacity=".55"/><g fill="{t["accent"]}">' + "".join(f'<circle cx="{x}" cy="{y}" r="8"/>' for x, y in J.values()) + "</g>"
    if dark:
        light = f"""<path d="M842 0H958L1168 505H632Z" fill="url(#cone)"/><rect x="842" y="0" width="116" height="9" rx="4" fill="{t['glow']}"/>
<ellipse cx="900" cy="508" rx="300" ry="50" fill="url(#pool)"/><ellipse cx="900" cy="508" rx="246" ry="34" fill="none" stroke="{t['glow']}" stroke-width="16" opacity=".16"/>"""
    else:
        # De día no hay foco: sol bajo y sombra larga.
        light = f"""<path d="M0 470H{W}V{H}H0Z" fill="{t['surface']}"/><g transform="translate(900 508) skewX(-74) scale(1 -.13) translate(-900 -508)" opacity=".2" fill="none" stroke="{t['text']}" stroke-linecap="round" stroke-linejoin="round"><path d="{seg('lp', 'lk', 'la')}{seg('rp', 'rk', 'ra')}" stroke-width="42"/><path d="{seg('ls', 'le', 'lh')}{seg('rs', 're', 'rh')}" stroke-width="28"/><path d="M880 210V310H920V210Z" stroke-width="70"/><path d="M900 110V122" stroke-width="72"/></g>"""
    size = big.fit("USPORTS", 540)
    text = f"""<path d="{big.path('USPORTS', 60, 290, size)}" fill="{t['text']}"/>
<g fill="{t['text']}"><path d="{body.path('Your court. Your avatar.', 64, 366, 44)}"/><path d="{body.path('Your numbers.', 64, 422, 44)}"/></g>"""
    defs = f"""<linearGradient id="cone" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{t['glow']}" stop-opacity=".42"/><stop offset="1" stop-color="{t['glow']}" stop-opacity=".03"/></linearGradient>
<radialGradient id="pool"><stop stop-color="{t['glow']}" stop-opacity=".34"/><stop offset="1" stop-color="{t['glow']}" stop-opacity="0"/></radialGradient>
<clipPath id="scan"><rect class="wipe" x="560" y="40" width="640" height="490"/></clipPath>"""
    css = """.wipe{animation:wipe 9s linear infinite;transform-origin:0 40px}.beam{animation:beam 9s linear infinite}.pose{animation:pose 9s linear infinite}
.ball{animation:drib .9s cubic-bezier(.5,0,.9,.6) infinite alternate}.arm{animation:arm .9s cubic-bezier(.5,0,.9,.6) infinite alternate;transform-origin:1000px 252px}
@keyframes wipe{0%,8%{transform:scaleY(0)}30%,96%{transform:scaleY(1)}100%{transform:scaleY(0)}}
@keyframes beam{0%,7%{transform:translateY(0);opacity:0}8%{opacity:1}30%{transform:translateY(490px);opacity:1}32%,100%{transform:translateY(490px);opacity:0}}
@keyframes pose{0%,29%{opacity:1}31%,95%{opacity:0}100%{opacity:1}}
@keyframes drib{to{transform:translateY(124px)}}@keyframes arm{to{transform:rotate(-9deg)}}"""
    b = f"""{light}<ellipse cx="900" cy="508" rx="246" ry="34" fill="none" stroke="{t['court']}" stroke-width="6"/>{text}
<g class="pose" opacity="0">{pose}</g><g clip-path="url(#scan)">{avatar}</g>
<g transform="translate(1046 352)"><g class="ball">{ball(31, t)}</g></g>
<g class="beam" opacity="0"><rect x="730" y="36" width="340" height="6" rx="3" fill="{t['accent']}"/></g>"""
    return svg("USports", "A scan line turns a player's pose points into an avatar dribbling a basketball on a painted court circle.", css, b, t, defs)


def fichaje(t, dark, big, body):
    """A + C con el avatar 3D de USports: el QR forma su silueta y el escaneo lo revela botando el balón."""
    av = json.loads((OUT / "avatar3d" / "avatar.json").read_text())
    G, c, ox, oy = 37, 12, 678, 36
    k, ax, ay = .95, 900 - 224 * .95, 3  # escala y posición del avatar: los pies caen en el círculo
    rnd = random.Random(7)

    def inside(x, y):
        """Si ese punto cae dentro del avatar o del balón en el primer fotograma."""
        u, v = int((x - ax) / k / 4), int((y - ay) / k / 4)
        return 0 <= v < len(av["mask"]) and 0 <= u < len(av["mask"][0]) and av["mask"][v][u] == "1"
    finder = lambda x, y: (x < 8 and y < 8) or (x > G - 9 and y < 8) or (x < 8 and y > G - 9)
    # El mosaico baja dos filas más que el código: el avatar pisa la cancha.
    cells = [(x, y) for y in range(G + 2) for x in range(G) if inside(ox + (x + .5) * c, oy + (y + .5) * c)]
    taken = set(cells)
    free = [(x, y) for x in range(G) for y in range(G) if not finder(x, y)]
    halo = lambda x, y: any((x + i, y + j) in taken for i in (-1, 0, 1) for j in (-1, 0, 1))
    rest = [q for q in free if not halo(*q) and rnd.random() < .4]
    src = rnd.sample([q for q in free if q not in set(rest)], len(cells))
    s = c - 1.4
    sq = lambda x, y: f"M{ox + x * c} {oy + y * c}h{s:.1f}v{s:.1f}h-{s:.1f}z"
    mods = "".join(f'<path d="{sq(x, y)}" style="--x:{(sx - x) * c}px;--y:{(sy - y) * c}px"/>' for (x, y), (sx, sy) in zip(cells, src))
    eyes = "".join(f'<path d="M{ox + x * c} {oy + y * c}h{7 * c}v{7 * c}h-{7 * c}zm{c} {c}v{5 * c}h{5 * c}v-{5 * c}zm{c} {c}h{3 * c}v{3 * c}h-{3 * c}z" fill-rule="evenodd"/>' for x, y in ((0, 0), (G - 7, 0), (0, G - 7)))

    # Dribleo: 14 botes por ciclo. Hasta que acaba el escaneo se ve quieto el fotograma 0.
    n, cycles, start = len(av["frames"]), 14, 8
    order = [*range(n), *range(n - 2, 0, -1)]
    steps, dur = cycles * len(order), av["period"] * cycles
    shown = [order[i % len(order)] if i >= start * len(order) else 0 for i in range(steps)]
    figure, css_f, hidden = "", "", ' visibility="hidden"'
    for f, layers in enumerate(av["frames"]):
        stops, last = "", None
        for i, v in enumerate(shown):
            if (v == f) != last:
                last = v == f
                stops += f"{i * 100 / steps:.2f}%{{visibility:{'visible' if last else 'hidden'}}}"
        css_f += f".f{f}{{animation:f{f} {dur:.2f}s step-end infinite}}@keyframes f{f}{{{stops}100%{{visibility:{'visible' if shown[0] == f else 'hidden'}}}}}"
        # El trazo del mismo color cierra las rendijas entre zonas.
        paths = "".join(f'<path fill="{col}" stroke="{col}" d="{d}"/>' for col, d in layers)
        figure += f'<g class="f{f}"{hidden if f else ""}>{paths}</g>'
    place = f'transform="translate({ax:.1f} {ay}) scale({k / 10})"'
    ring = f'<ellipse cx="900" cy="506" rx="246" ry="36" fill="none" stroke="{t["court"]}" stroke-width="6"/>'
    if dark:
        light = f"""<path d="M842 0H958L1168 505H632Z" fill="url(#cone)"/><rect x="842" y="0" width="116" height="9" rx="4" fill="{t['glow']}"/>
<ellipse cx="900" cy="506" rx="300" ry="50" fill="url(#pool)"/><ellipse cx="900" cy="506" rx="246" ry="36" fill="none" stroke="{t['glow']}" stroke-width="16" opacity=".16"/>{ring}
<g class="cast"><ellipse cx="904" cy="506" rx="104" ry="13" fill="#000" opacity=".45"/></g>"""
    else:
        light = f"""<path d="M0 470H{W}V{H}H0Z" fill="{t['surface']}"/>{ring}<g class="cast"><g transform="translate(900 506) skewX(-74) scale(1 -.13) translate(-900 -506)" opacity=".2"><path {place} d="{av['silhouette']}" fill="{t['text']}"/></g></g>"""
    defs = f"""<linearGradient id="cone" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{t['glow']}" stop-opacity=".42"/><stop offset="1" stop-color="{t['glow']}" stop-opacity=".03"/></linearGradient>
<radialGradient id="pool"><stop stop-color="{t['glow']}" stop-opacity=".34"/><stop offset="1" stop-color="{t['glow']}" stop-opacity="0"/></radialGradient>
<clipPath id="scan"><rect class="wipe" x="560" y="30" width="640" height="500"/></clipPath><clipPath id="below"><rect class="below" x="560" y="30" width="640" height="500"/></clipPath>"""
    a = f"{dur:.2f}s linear infinite"
    css = f""".wipe{{animation:wipe {a};transform-origin:0 30px}}.below{{animation:below {a};transform-origin:0 530px}}.beam{{animation:beam {a}}}
.mos{{animation:mos {a}}}.mos path{{animation:mod {dur:.2f}s cubic-bezier(.7,0,.2,1) infinite}}.rest{{animation:rest {a}}}.show{{animation:show {a}}}.cast{{animation:cast {a}}}
@keyframes cast{{0%,22%{{opacity:0}}33%,93%{{opacity:1}}97%,100%{{opacity:0}}}}
@keyframes mod{{0%,13%{{transform:translate(var(--x),var(--y))}}31%,94%{{transform:none}}95%,100%{{transform:translate(var(--x),var(--y))}}}}
@keyframes mos{{0%,93%{{opacity:1}}94%,96%{{opacity:0}}100%{{opacity:1}}}}
@keyframes rest{{0%,13%{{opacity:1}}31%,95%{{opacity:.16}}100%{{opacity:1}}}}
@keyframes wipe{{0%,38%{{transform:scaleY(0)}}56%,97%{{transform:scaleY(1)}}98%,100%{{transform:scaleY(0)}}}}
@keyframes below{{0%,38%{{transform:scaleY(1)}}56%,94%{{transform:scaleY(0)}}95%,100%{{transform:scaleY(1)}}}}
@keyframes show{{0%,93%{{opacity:1}}97%,100%{{opacity:0}}}}
@keyframes beam{{0%,37.5%{{transform:none;opacity:0}}38%{{transform:none;opacity:1}}56%{{transform:translateY(500px);opacity:1}}57%,100%{{transform:translateY(500px);opacity:0}}}}
{css_f}"""
    b = f"""{light}<path class="rest" d="{''.join(sq(*q) for q in rest)}" fill="{t['text']}" opacity=".16"/><g fill="{t['text']}">{eyes}</g>
<path d="{big.path('USPORTS', 60, 290, big.fit('USPORTS', 540))}" fill="{t['text']}"/>
<g fill="{t['text']}"><path d="{body.path('Scan in.', 64, 366, 46)}"/><path d="{body.path('Play as your avatar.', 64, 424, 46)}"/></g>
<g clip-path="url(#below)"><g class="mos" fill="{t['text']}" opacity="0">{mods}</g></g>
<g class="show"><g clip-path="url(#scan)"><g {place} stroke-width="5" stroke-linejoin="round">{figure}</g></g></g>
<g class="beam" opacity="0"><rect x="660" y="27" width="480" height="6" rx="3" fill="{t['accent']}"/></g>"""
    return svg("USports", "The modules of a QR code rearrange into a player, and a scan line turns that player into a 3D avatar dribbling a basketball.", css, b, t, defs)


def rastro(t, dark, big, body):
    """El mapa de calor: un jugador cruza la cancha y el nombre se calienta por donde pasa."""
    s, ox, oy = 40, 40, -20  # 1 m = 40 u; 28 x 15 m, las bandas quedan justo fuera
    p = lambda x, y: f"{ox + x * s:.1f} {oy + y * s:.1f}"
    dy = math.sqrt(6.75 ** 2 - 6.6 ** 2)

    def half(f):
        q = lambda x, y: p(28 - x if f else x, y)
        sw = 0 if f else 1
        return (f"M{q(0, 5.05)}L{q(5.8, 5.05)}L{q(5.8, 9.95)}L{q(0, 9.95)}M{q(5.8, 5.7)}A{1.8 * s} {1.8 * s} 0 0 {sw} {q(5.8, 9.3)}"
                f"M{q(0, .9)}L{q(1.575 + dy, .9)}A{6.75 * s} {6.75 * s} 0 0 {sw} {q(1.575 + dy, 14.1)}L{q(0, 14.1)}M{q(1.2, 6.6)}L{q(1.2, 8.4)}")
    court = f'M{p(0, 0)}H{ox + 28 * s}V{oy + 15 * s}H{ox}ZM{p(14, 0)}V{oy + 15 * s}{half(0)}{half(1)}'
    # Recorrido: Catmull-Rom muestreado a velocidad constante.
    pts = [(90, 280), (190, 400), (330, 330), (400, 150), (540, 130), (610, 300), (740, 410), (860, 290), (880, 130), (1010, 130), (1097, 268)]
    P, fine = [pts[0], *pts, pts[-1]], []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for n in range(40):
            u = n / 40
            fine.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u ** 3) for k in (0, 1)))
    fine.append(pts[-1])
    acc = [0]
    for a, b in itertools.pairwise(fine):
        acc.append(acc[-1] + math.dist(a, b))
    at = lambda f: fine[min(range(len(fine)), key=lambda i: abs(acc[i] - f * acc[-1]))]
    N, T0, T1 = 48, 6, 62  # % del ciclo en que corre
    route = [at(i / N) for i in range(N + 1)]
    trail = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in fine[::4] + [fine[-1]])
    ex, ey = route[-1]
    frames = "".join(f"{T0 + (T1 - T0) * i / N:.2f}%{{transform:translate({x - ex:.0f}px,{y - ey:.0f}px)}}" for i, (x, y) in enumerate(route))
    size = big.fit("USPORTS", 960)
    name = big.path("USPORTS", 120, 398, size)
    blobs, css_b = "", ""
    for n in range(16):
        f = (n + .5) / 16
        x, y = at(f)
        a = T0 + (T1 - T0) * f
        blobs += f'<circle class="h h{n}" cx="{x:.0f}" cy="{y:.0f}" r="{112 + 26 * math.sin(n * 2.1):.0f}" fill="url(#heat)"/>'
        css_b += f".h{n}{{animation-name:h{n}}}@keyframes h{n}{{0%,{a - 2:.1f}%{{opacity:0}}{a + 5:.1f}%,95%{{opacity:1}}100%{{opacity:0}}}}"
    hot = t["glow"] if dark else "#FFB35C"
    defs = f"""<radialGradient id="heat"><stop stop-color="{t['accent']}"/><stop offset=".45" stop-color="{t['accent']}" stop-opacity=".8"/><stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/></radialGradient>
<clipPath id="name"><path d="{name}"/></clipPath>"""
    tag = "See where you played."
    tx = 600 - body.width(tag, 46) / 2
    css = f""".h{{animation:9s linear infinite}}{css_b}
.trail{{animation:trail 9s linear infinite}}.run{{animation:run 9s linear infinite}}
@keyframes trail{{0%,{T0}%{{stroke-dashoffset:1}}{T1}%,95%{{stroke-dashoffset:0;opacity:1}}99%{{stroke-dashoffset:0;opacity:0}}100%{{stroke-dashoffset:1;opacity:0}}}}
@keyframes run{{0%{{transform:translate({route[0][0] - ex:.0f}px,{route[0][1] - ey:.0f}px)}}{frames}95%{{transform:none;opacity:1}}98%{{transform:none;opacity:0}}100%{{transform:translate({route[0][0] - ex:.0f}px,{route[0][1] - ey:.0f}px);opacity:1}}}}"""
    b = f"""<path d="{court}" fill="none" stroke="{t['court']}" stroke-width="5" opacity="{'.42' if dark else '1'}"/><circle cx="600" cy="280" r="72" fill="none" stroke="{t['court']}" stroke-width="5" opacity="{'.42' if dark else '1'}"/>
<rect x="{tx - 26:.0f}" y="446" width="{1200 - 2 * tx + 52:.0f}" height="74" fill="{t['bg']}"/>
<g opacity="{'.2' if dark else '.24'}">{blobs}</g>
<path d="{name}" fill="{t['text']}"/><g clip-path="url(#name)">{blobs}</g>
<g fill="none" stroke-linecap="round" stroke-linejoin="round"><path class="trail" d="{trail}" pathLength="1" stroke-dasharray="1 1" stroke="{t['bg']}" stroke-width="13"/><path class="trail" d="{trail}" pathLength="1" stroke-dasharray="1 1" stroke="{hot}" stroke-width="6"/></g>
<g transform="translate({ex:.1f} {ey:.1f})"><g class="run"><circle r="27" fill="{t['bg']}"/>{ball(22, t)}</g></g>
<path d="{body.path(tag, tx, 499, 46)}" fill="{t['text']}"/>"""
    return svg("USports", "A basketball crosses a court seen from above; its path heats up the letters of the USports name like a heatmap.", css, b, t, defs)


def codigo(t, dark, big, body):
    """El QR de la cancha: sus módulos se reordenan y forman a quien juega."""
    G, c, ox, oy = 37, 13, 50, 40
    rnd = random.Random(23)
    # Bandeja a una mano: rodilla arriba, pierna de impulso extendida.
    caps = [((18.6, 13), (18.2, 20), 2.6), ((21, 12.6), (24, 8.6), 1.25), ((24, 8.6), (22.8, 5.6), 1.05),
            ((16, 12.8), (12, 16), 1.2), ((12, 16), (9.6, 12.8), 1.0), ((17, 20.6), (12.4, 22.8), 1.75), ((12.4, 22.8), (13.4, 28.6), 1.25),
            ((13.4, 28.8), (11, 29.6), .95), ((19.4, 20.6), (23.2, 27), 1.7), ((23.2, 27), (27, 32.6), 1.3), ((27, 32.8), (29.6, 32.6), .95)]

    def near(x, y, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        u = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
        return math.hypot(x - a[0] - u * dx, y - a[1] - u * dy)
    cells = {}
    for gy in range(G):
        for gx in range(G):
            x, y = gx + .5, gy + .5
            if math.hypot(x - 22.5, y - 2.5) < 2.6:
                cells[gx, gy] = "b"
            elif math.hypot(x - 18, y - 7.5) < 2.2 or any(near(x, y, a, b) < r for a, b, r in caps):
                cells[gx, gy] = "p"
    finder = lambda x, y: (x < 8 and y < 8) or (x > G - 9 and y < 8) or (x < 8 and y > G - 9)
    free = [(x, y) for x in range(G) for y in range(G) if not finder(x, y)]
    cells = {k: v for k, v in cells.items() if not finder(*k)}
    halo = lambda x, y: any((x + i, y + j) in cells for i in (-1, 0, 1) for j in (-1, 0, 1))
    rest = [q for q in free if not halo(*q) and rnd.random() < .42]
    pool = [q for q in free if q not in set(rest)]
    src = rnd.sample(pool, len(cells))
    order = sorted(cells, key=lambda q: (q[1], q[0]))
    sq = lambda x, y: f"M{ox + x * c} {oy + y * c}h{c - 1.5}v{c - 1.5}h-{c - 1.5}z"
    mods = ""
    for (x, y), (sx, sy) in zip(order, src):
        mods += f'<path class="m{" o" if cells[x, y] == "b" else ""}" d="{sq(x, y)}" style="--x:{(sx - x) * c}px;--y:{(sy - y) * c}px;animation-delay:{(G - y) * 16}ms"/>'
    eyes = "".join(f'<path d="M{ox + x * c} {oy + y * c}h{7 * c}v{7 * c}h-{7 * c}zm{c} {c}v{5 * c}h{5 * c}v-{5 * c}zm{c} {c}h{3 * c}v{3 * c}h-{3 * c}z" fill-rule="evenodd"/>' for x, y in ((0, 0), (G - 7, 0), (0, G - 7)))
    x0 = 612
    size = big.fit("USPORTS", 530)
    css = f""".m{{animation:m 8s cubic-bezier(.7,0,.2,1) infinite both}}.o{{animation-name:m,o}}.rest{{animation:rest 8s linear infinite}}
@keyframes m{{0%,14%{{transform:translate(var(--x),var(--y))}}34%,88%{{transform:none}}100%{{transform:translate(var(--x),var(--y))}}}}
@keyframes o{{0%,16%{{fill:{t['text']}}}32%,90%{{fill:{t['accent']}}}100%{{fill:{t['text']}}}}}
@keyframes rest{{0%,16%{{fill:{t['text']}}}34%,88%{{fill:{t['dim']}}}100%{{fill:{t['text']}}}}}"""
    b = f"""<path class="rest" d="{''.join(sq(*q) for q in rest)}" fill="{t['dim']}"/><g fill="{t['text']}">{eyes}</g>
<g fill="{t['text']}">{mods.replace('class="m o"', f'class="m o" fill="{t["accent"]}"')}</g>
<path d="{big.path('USPORTS', x0, 290, size)}" fill="{t['text']}"/>
<g fill="{t['text']}"><path d="{body.path('Scan the code.', x0 + 4, 366, 46)}"/><path d="{body.path('Join the game.', x0 + 4, 424, 46)}"/></g>"""
    return svg("USports", "The modules of a QR code rearrange into a basketball player going up for a layup.", css, b, t)


if __name__ == "__main__":
    fonts = Path(sys.argv[1])
    big, body = Face(fonts / "BigShouldersDisplay-var.ttf", 800), Face(fonts / "Manrope-var.ttf", 700)
    for name, draw in (("fichaje", fichaje), ("foco", foco), ("rastro", rastro), ("codigo", codigo)):
        for theme, t in THEMES.items():
            f = OUT / f"{name}-{theme}.svg"
            f.write_text(draw(t, theme == "dark", big, body), encoding="utf-8")
            print(f.name, f"{f.stat().st_size / 1024:.0f} KB")
