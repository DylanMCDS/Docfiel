"""USports: el QR de la cancha arma tu avatar, que bota, tira y encesta. El avatar es el modelo real del producto."""
import json
import math
import random
from pathlib import Path

from kit import GRAVITY, OUT, SOFT, Reel, ellipse, line, n, svg

LIGHT = {"bg": "#f3f4f5", "ink": "#0b0d10", "soft": "#59636e", "line": "#bcc5cd", "shade": "#e6e9ec", "accent": "#f04e14"}
DARK = {"bg": "#0e1115", "ink": "#f4f1ea", "soft": "#a0a8b2", "line": "#3a434e", "shade": "#171c22", "accent": "#ff5a1f"}
SHOT = json.loads((Path(__file__).parent / "avatar" / "shot.json").read_text())


def at(mx, mz, h=0.0):
    """De metros en la cancha (28 x 15) a la pantalla: medio campo, visto desde la banda."""
    z = 1 + (15 - mz) / 14
    return 600 + (mx - 18.74) * 87.5 / z, 79 + (325 - h * 87.5) / z


def draw(t):
    reel, end = Reel(13), 13
    arc = lambda cx, cz, r, a, b, s=6: [(cx + r * math.cos(math.radians(k)), cz + r * math.sin(math.radians(k))) for k in range(a, b + 1, s)]
    flat = lambda pts, close=False: line([at(*p) for p in pts], close)
    floor = flat(((0, 0), (28, 0), (28, 15), (0, 15)), True)
    court = floor + flat(((14, 0), (14, 15))) + flat(((28, 5.05), (22.2, 5.05), (22.2, 9.95), (28, 9.95))) + flat(arc(22.2, 7.5, 1.8, 90, 270)) + flat([(28, 14.1), *arc(26.43, 7.5, 6.75, 102, 258), (28, .9)])
    ring = flat(arc(14, 7.5, 3.2, 0, 354), True)
    fx, fy = at(14, 7.5)

    # El QR en el suelo. Es un mosaico con su aspecto: no codifica nada.
    rnd, c = random.Random(7), 4.2 / 21
    cell = lambda x, y, w=1.0, h=1.0: flat(((11.9 + x * c, 5.4 + y * c), (11.9 + (x + w) * c, 5.4 + y * c), (11.9 + (x + w) * c, 5.4 + (y + h) * c), (11.9 + x * c, 5.4 + (y + h) * c)), True)
    eyes = "".join(cell(x, y, 7, 7) + cell(x + 1, y + 1, 5, 5) + cell(x + 2, y + 2, 3, 3) for x, y in ((0, 0), (14, 0), (0, 14)))
    free = [(x, y) for y in range(21) for x in range(21) if not ((x < 8 and y < 8) or (x > 12 and y < 8) or (x < 8 and y > 12)) and rnd.random() < .5]
    code = "".join(cell(x, y, 1.02 if (x + 1, y) in free else .92, .92) for x, y in free)

    # El avatar: su silueta se arma con módulos del QR y luego se revela.
    k = .19
    left, top = fx - 520 * k + 6, fy + 9 - 1255 * k
    size, tiles = 9.4, []
    step = size / k / 10
    for row in range(int(130 / step)):
        for col in range(int(104 / step)):
            u, v = int((col + .5) * step), int((row + .5) * step)
            if SHOT["mask"][v][u] == "1":
                tiles.append((left + col * size, top + row * size))
    fly = ""
    for i, (x, y) in enumerate(tiles):
        qx, qy = rnd.choice(free)
        sx, sy = at(11.9 + (qx + .5) * c, 5.4 + (qy + .5) * c)
        fly += f'<path style="--x:{n(sx - x - 4)}px;--y:{n(sy - y - 4)}px;--d:{(sy - fy + 40) * .004 + rnd.random() * .25:.2f}s" d="M{n(x)} {n(y)}h8.4v8.4h-8.4z"/>'
    tile = reel.move((0, "transform:translate(var(--x),var(--y)) scale(1,.3);opacity:0"), (.7, "transform:translate(var(--x),var(--y)) scale(1,.3);opacity:0"), (.8, "opacity:1;transform:translate(var(--x),var(--y)) scale(1,.3)", SOFT),
                     (1.8, "transform:none;opacity:1"), (2.25, "transform:none;opacity:1"), (2.4, "transform:none;opacity:0"), (end - .1, "transform:none;opacity:0"), (end, "transform:translate(var(--x),var(--y)) scale(1,.3);opacity:0"))

    # El guion de poses, en segundos.
    script, now = [(0, "mano")], 2.6
    for _ in range(3):
        for pose in ("mano", "baja", "suelo", "baja"):
            script.append((now, pose))
            now += .16
    release = now + .62
    script += [(now, "carga"), (now + .4, "sube"), (release, "suelta"), (release + .62, "cae")]
    score = release + 1.25
    for i in range(6):
        script.append((score + .1 + i * .28, "celebra" if i % 2 else "celebra2"))
    figure = ""
    for name, layers in SHOT["frames"].items():
        stops, on = [], None
        for s, pose in script:
            if (pose == name) != on:
                on = pose == name
                stops.append((s, f"visibility:{'visible' if on else 'hidden'}", "step-end"))
        klass = reel.move(*stops, (end, f"visibility:{'visible' if name == 'mano' else 'hidden'}"))
        paths = "".join(f'<path fill="{col}" stroke="{col}" d="{d}"/>' for col, d in layers)
        figure += f'<g class="{klass}"{"" if name == "celebra" else HIDDEN}>{paths}</g>'
    hops = [(0, "transform:none"), (release - .08, "transform:none", OUT), (release + .24, "transform:translateY(-34px)", GRAVITY), (release + .62, "transform:none")]
    for i in range(3):
        s = score + .1 + i * .56
        hops += [(s + .2, "transform:none", OUT), (s + .38, "transform:translateY(-15px)", GRAVITY), (s + .56, "transform:none")]
    hop = reel.move(*hops, (end, "transform:none"))
    wipe = reel.move((0, "transform:scaleY(0)"), (1.9, "transform:scaleY(0)", SOFT), (2.4, "transform:none"), (end - .9, "transform:none", SOFT), (end - .4, "transform:scaleY(0)"), (end, "transform:scaleY(0)"))
    shadow = reel.show(2.1, end - .8, .3)

    # El tiro: una parábola por tres puntos y, después, la caída por la red.
    (hx, hy), (bx, by) = at(26.43, 7.5, 3.05), (left + 790 * k, top + 640 * k - 20)
    gone, rest = score + 1.9, (hx - 1, hy - 15)
    peak, mid = 34, (bx + hx) / 2 - 20

    def fall(x):
        return sum(yi * math.prod((x - xj) / (xi - xj) for xj, _ in pts if xj != xi) for xi, yi in pts)
    pts = ((bx, by), (mid, peak), (hx, hy - 6))
    rel = lambda x, y: f"transform:translate({n(x - rest[0])}px,{n(y - rest[1])}px)"
    stops = [(0, rel(bx, by) + ";opacity:0"), (release - .02, rel(bx, by) + ";opacity:0"), (release, rel(bx, by) + ";opacity:1")]
    stops += [(release + 1.25 * i / 16, rel(bx + (hx - bx) * i / 16, fall(bx + (hx - bx) * i / 16)) + ";opacity:1") for i in range(1, 17)]
    ground = at(26.43, 7.5)[1] - 10
    stops += [(score + .16, rel(hx, hy + 30) + ";opacity:1", GRAVITY), (score + .55, rel(hx, ground) + ";opacity:1", OUT), (score + .82, rel(hx - 16, ground - 62) + ";opacity:1", GRAVITY), (score + 1.09, rel(hx - 32, ground) + ";opacity:1", OUT),
              (score + 1.26, rel(hx - 42, ground - 22) + ";opacity:1", GRAVITY), (score + 1.43, rel(hx - 52, ground) + ";opacity:1"), (gone, rel(hx - 74, ground) + ";opacity:1"), (gone + .3, rel(hx - 80, ground) + ";opacity:0"), (end, rel(bx, by) + ";opacity:0")]
    ball = f'<g class="{reel.move(*stops)}"><circle cx="{n(rest[0])}" cy="{n(rest[1])}" r="11" fill="{t["accent"]}"/><path d="M{n(rest[0] - 11)} {n(rest[1])}h22M{n(rest[0])} {n(rest[1] - 11)}v22" stroke="{t["ink"] if t["bg"] > "#8" else t["bg"]}" stroke-width="1.5" fill="none"/></g>'
    dots = "".join(f"M{n(bx + (hx - bx) * i / 40)} {n(fall(bx + (hx - bx) * i / 40))}l.1 0" for i in range(1, 38))
    trail = reel.move((0, "transform:scaleX(0)"), (release, "transform:scaleX(0)"), (score, "transform:none"), (end - 1, "transform:none;opacity:1"), (end - .6, "transform:none;opacity:0"), (end, "transform:scaleX(0);opacity:0"))
    swish = reel.move((0, "transform:none"), (score, "transform:none", OUT), (score + .14, "transform:scale(.82,1.3)", "ease-in-out"), (score + .32, "transform:scale(1.1,.86)", "ease-in-out"), (score + .5, "transform:none"), (end, "transform:none"))

    # La canasta, de línea fina.
    foot, neck, arm = at(28.5, 7.5), at(28.5, 7.5, 3.1), at(26.95, 7.5, 3.45)
    board = line([at(26.85, 6.6, 4), at(26.85, 8.4, 4), at(26.85, 8.4, 2.95), at(26.85, 6.6, 2.95)], True)
    square = line([at(26.85, 7.2, 3.6), at(26.85, 7.8, 3.6), at(26.85, 7.8, 3.1), at(26.85, 7.2, 3.1)], True)
    rx, net = 22, ""
    for i in range(7):
        a, b = -rx + i * rx / 3, (-rx + i * rx / 3) * .55
        for s in (-1, 1):
            c1, c2 = a + s * rx / 3, b + s * rx * .55 / 3
            if abs(c1) <= rx + 1:
                net += f"M{n(hx + a)} {n(hy + 2)}L{n(hx + (c1 + c2) / 2)} {n(hy + 20)}L{n(hx + b)} {n(hy + 38)}"
    hoop = (f'<g fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"><path stroke-width="5" stroke="{t["soft"]}" d="M{n(foot[0])} {n(foot[1])}L{n(neck[0])} {n(neck[1])}Q{n(neck[0])} {n(arm[1])} {n(arm[0])} {n(arm[1])}"/>'
            f'<path d="{board}" fill="{t["bg"]}"/><path d="{square}" stroke-width="2"/><g class="{swish}" style="transform-origin:{n(hx)}px {n(hy)}px"><path d="{net}" stroke="{t["soft"]}" stroke-width="1.5"/></g></g>')
    rim = f'<path d="M{n(hx - rx)} {n(hy)}A{rx} 6 0 0 0 {n(hx + rx)} {n(hy)}" fill="none" stroke="{t["accent"]}" stroke-width="4" stroke-linecap="round"/>'
    back = f'<path d="M{n(hx - rx)} {n(hy)}A{rx} 6 0 0 1 {n(hx + rx)} {n(hy)}H{n(at(26.85, 7.5)[0] - 3)}" fill="none" stroke="{t["accent"]}" stroke-width="4" stroke-linecap="round"/>'

    lit = reel.move((0, "stroke-dashoffset:1;opacity:0"), (.15, "stroke-dashoffset:1;opacity:1", SOFT), (1.1, "stroke-dashoffset:0;opacity:1"), (end - .9, "stroke-dashoffset:0;opacity:1"), (end - .4, "stroke-dashoffset:0;opacity:0"), (end, "stroke-dashoffset:1;opacity:0"))
    body = (f'<path d="{floor}" fill="{t["shade"]}"/><g fill="none" stroke="{t["soft"]}" stroke-width="2.5" stroke-linejoin="round"><path d="{court}"/></g>'
            f'<path d="{ring}" fill="{t["bg"]}" stroke="{t["soft"]}" stroke-width="2.5"/><path d="{code}{eyes}" fill="{t["soft"]}" fill-rule="evenodd"/>'
            f'<path class="{lit}" pathLength="1" stroke-dasharray="1" d="{ring}" fill="none" stroke="{t["accent"]}" stroke-width="5"/>'
            f'{hoop}{back}<g clip-path="url(#trail)"><path d="{dots}" fill="none" stroke="{t["soft"]}" stroke-width="4" stroke-linecap="round"/></g>{ball}{rim}'
            f'<g class="{shadow}">{ellipse(fx + 2, fy + 5, 46, 11, f""" fill="{t["ink"]}" opacity=".28" """.rstrip())}</g>'
            f'<g class="q" fill="{t["ink"]}">{fly.replace("<path ", f"""<path class="{tile}" opacity="0" """)}</g>'
            f'<g clip-path="url(#rise)"><g class="{hop}"><g transform="translate({n(left)} {n(top)}) scale({k})" stroke-width="4" stroke-linejoin="round">{figure}</g></g></g>'
            f'<path transform="translate(60 503)" d="{SHOT["name"]}" fill="{t["ink"]}"/><path transform="translate(1140 501)" d="{SHOT["phrase"]}" fill="{t["soft"]}"/>')
    defs = (f'<clipPath id="rise"><rect class="{wipe}" style="transform-origin:{n(fx)}px {n(fy + 20)}px" x="{n(fx - 130)}" y="0" width="260" height="{n(fy + 20)}"/></clipPath>'
            f'<clipPath id="trail"><rect class="{trail}" style="transform-origin:{n(bx)}px 0" x="{n(bx)}" y="0" width="{n(hx - bx)}" height="400"/></clipPath>')
    return svg("USports", "Media cancha de baloncesto a línea fina. Los módulos del código QR del centro se elevan y arman al avatar de quien lo escaneó, que bota el balón, tira y encesta.", t, reel, body, 536,
               css=".q path{transform-box:fill-box}", defs=defs)


HIDDEN = ' visibility="hidden"'
