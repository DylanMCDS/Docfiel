"""tamiz, biblioteca ficticia: llueven líneas de registro, el ruido se cuela y quedan las que importan."""
import random

from kit import GRAVITY, OUT, PLAIN, Reel, ellipse, lettering, line, n, polar, svg

LIGHT = {"bg": "#f8f9f9", "ink": "#1a2226", "soft": "#56636a", "line": "#c3cccf", "shade": "#e9edee", "accent": "#0b7a75"}
DARK = {"bg": "#11181b", "ink": "#e6ecee", "soft": "#97a5ab", "line": "#3b484d", "shade": "#1a2327", "accent": "#45c1b6"}


def draw(t):
    rnd, reel = random.Random(9), Reel(11)
    cx, cy, r, k, wall = 346, 194, 262, .33, 70

    def log(x, y, words, width, gap=11):
        """Una línea de registro: una marca de hora y palabras."""
        d = ""
        for w in words:
            d += f"M{n(x)} {n(y)}h{w}"
            x += w + width + gap
        return d

    # La malla: dos familias de hilos sobre un plano que se comba en el centro.
    inner, depth, sag = r - 13, 30, 16

    def mesh(u, v):
        x, y = u * .87 - v * .5, u * .5 + v * .87
        return cx + x, cy + depth + sag * (1 - (u * u + v * v) / inner ** 2) + y * k
    threads = ""
    for a in range(-240, 241, 24):
        reach = (inner ** 2 - a * a) ** .5 if abs(a) < inner else 0
        ts = [-reach + 2 * reach * i / 8 for i in range(9)]
        threads += line([mesh(a, b) for b in ts]) + line([mesh(b, a) for b in ts])

    # Lo que cae por debajo: migas de línea, cada vez menos.
    crumbs = ""
    for i in range(34):
        x, y = cx - 205 + i * 410 / 33 + rnd.uniform(-8, 8), 334 + 146 * ((i * .618) % 1)
        w = rnd.choice((8, 12, 18, 26))
        c = reel.move((0, f"transform:translateY({n(300 - y)}px)", GRAVITY), (2.4, f"transform:translateY({n(500 - y)}px)"), seconds=2.4)
        crumbs += f'<path class="{c}" style="--d:-{rnd.random() * 2.4:.2f}s" d="M{n(x)} {n(y)}h{w}"/>'

    # Lo que entra: líneas completas, todas iguales de tenues.
    rain = ""
    for i, (x, y, words) in enumerate(((196, 14, (34, 70, 46)), (352, 40, (34, 92, 30)), (236, 68, (34, 40, 84)), (398, 96, (34, 58)), (262, 122, (34, 96, 28)), (330, 150, (34, 44, 62)))):
        c = reel.move((0, f"transform:translateY({-y - 30}px);opacity:1", GRAVITY), (1.86, f"transform:translateY({212 - y}px);opacity:1"), (2, f"transform:translateY({220 - y}px);opacity:0"), (2.1, f"transform:translateY({-y - 30}px);opacity:0"), seconds=2.1)
        rain += f'<path class="{c}" style="--d:-{i * .35:.2f}s" d="{log(x, y, words, 5)}"/>'

    # Las tres que importan caen con peso, rebotan y se quedan.
    kept = ""
    for i, (x, v, words) in enumerate(((238, -78, (38, 86, 52)), (206, -8, (38, 50, 118, 30)), (250, 58, (38, 102, 44)))):
        y, at = cy + depth + sag - 8 + v * k * 1.1, .9 + i * 1.3
        c = reel.move((0, "transform:translateY(-300px)"), (at, "transform:translateY(-300px)", GRAVITY), (at + .5, "transform:none", OUT), (at + .64, "transform:translateY(-13px)", GRAVITY),
                      (at + .78, "transform:none;opacity:1"), (10.2, "transform:none;opacity:1"), (10.7, "transform:none;opacity:0"), (11, "transform:translateY(-300px);opacity:0"))
        kept += f'<path class="{c}" d="{log(x, y, words, 8)}"/>'

    # El vaivén del tamizado, y la malla que cede con cada golpe.
    sift = [(0, "transform:none")] + [(.3 + i * .2, f"transform:translateX({(-1) ** i * (6 if 0 < i < 20 else 2)}px)", "ease-in-out") for i in range(22)] + [(4.8, "transform:none"), (11, "transform:none")]
    give = [(0, "transform:none")]
    for i in range(3):
        at = 1.4 + i * 1.3
        give += [(at, "transform:none", OUT), (at + .1, "transform:translateY(7px)", OUT), (at + .4, "transform:none")]
    side = f"M{cx - r} {cy}V{cy + wall}A{r} {n(r * k)} 0 0 0 {cx + r} {cy + wall}V{cy}"
    band = f"M{cx - r} {cy + wall - 16}A{r} {n(r * k)} 0 0 0 {cx + r} {cy + wall - 16}"
    seam = "".join(f'<circle cx="{n(cx + polar(r, a)[0])}" cy="{n(cy + polar(r, a, k)[1] + h)}" r="3" stroke-width="2"/>' for a in (63, 69) for h in (20, 40))
    drum = (f'<g class="{reel.move(*sift)}">'
            f'<g fill="none" stroke="{t["ink"]}" stroke-width="3" stroke-linejoin="round">'
            f'<path d="{side}" fill="{t["shade"]}"/><path d="{band}" stroke-width="2"/>{seam}'
            f'{ellipse(cx, cy, r, r * k, f""" fill="{t["bg"]}" """.rstrip())}{ellipse(cx, cy, inner, inner * k, f""" fill="{t["shade"]}" stroke-width="2" """.rstrip())}</g>'
            f'<g clip-path="url(#hole)"><g class="{reel.move(*give, (11, "transform:none"))}">{ellipse(cx, cy + depth, inner, inner * k, f""" fill="{t["bg"]}" """.rstrip())}'
            f'<path d="{threads}" fill="none" stroke="{t["soft"]}" stroke-width="1.5" opacity=".55"/></g></g>')
    body = (f'<g fill="none" stroke="{t["line"]}" stroke-width="5" stroke-linecap="round">{crumbs}</g>{drum}'
            f'<g fill="none" stroke="{t["line"]}" stroke-width="5" stroke-linecap="round">{rain}</g>'
            f'<g fill="none" stroke="{t["accent"]}" stroke-width="8" stroke-linecap="round">{kept}</g></g>'
            + lettering("tamiz", 700, 236, 80, 9, t["ink"], PLAIN, 32) + f'<circle cx="{n(700 + (58 + 88 + 150 + 96) * .8)}" cy="{n(236 - 136 * .8)}" r="7" fill="{t["accent"]}"/>'
            f'<text class="p" fill="{t["soft"]}"><tspan x="696" y="318">Deja solo las líneas</tspan><tspan x="696" dy="56">que importan</tspan></text>')
    return svg("tamiz", "Líneas de un registro caen sobre un tamiz dibujado en alambre. El ruido se cuela por la malla en pedazos; tres líneas, en color, se quedan arriba.", t, reel, body,
               defs=f'<clipPath id="hole">{ellipse(cx, cy, inner, inner * k)}</clipPath>')
