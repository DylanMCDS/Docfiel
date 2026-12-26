"""Huerto, proyecto casero ficticio: un corte de la tierra, con lo que asoma y lo que crece debajo."""
import math
import random

from kit import HAND, OUT, Reel, lettering, n, svg

LIGHT = {"bg": "#f5f7f1", "ink": "#2b3a2f", "soft": "#5d6b60", "line": "#b9c4b8", "shade": "#e7ece2", "accent": "#c8382c", "sky": "sol"}
DARK = {"bg": "#141b17", "ink": "#e4ebe2", "soft": "#9aa89d", "line": "#445047", "shade": "#1e2822", "accent": "#ef6f5f", "sky": "luna"}
G = 326  # la línea de tierra


def draw(t):
    rnd, reel = random.Random(21), Reel(14)
    j = lambda v, a=1.5: v + rnd.uniform(-a, a)
    fill = f' fill="{t["bg"]}"'

    def leaf(x, y, deg, size, fat=.42):
        """Una hoja con su nervio; el relleno tapa lo que queda detrás."""
        c, s = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
        flip = -1 if c < 0 else 1
        p = lambda u, v: f"{n(x + size * (u * c - v * s * flip))} {n(y + size * (u * s + v * c * flip))}"
        return (f'<path{fill} d="M{p(0, 0)}C{p(.12, -fat)} {p(.66, -fat)} {p(1, 0)}C{p(.7, fat * .72)} {p(.22, fat * .8)} {p(0, 0)}Z"/>'
                f'<path stroke-width="2" d="M{p(0, 0)}Q{p(.45, -.07)} {p(.78, -.02)}"/>')

    def compound(x, y, deg, size):
        """Hoja de tomate: un tallo y cinco folíolos."""
        c, s = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
        at = lambda u: (x + size * u * c, y + size * u * s + size * .16 * u * u)
        tip = at(1)
        d = f'<path d="M{n(x)} {n(y)}Q{n(at(.5)[0])} {n(at(.5)[1] - 3)} {n(tip[0])} {n(tip[1])}"/>'
        for u, turn, k in ((.42, 62, .4), (.42, -62, .4), (.74, 52, .42), (.74, -52, .42)):
            d += leaf(*at(u), deg + turn, size * k, .4)
        return d + leaf(*tip, deg - 14, size * .56, .4)

    def plant(i, x, up, down="", grow=1.1):
        """Lo de arriba brota desde el suelo y se mece; lo de abajo baja a la vez."""
        at = .4 + i * .55
        rise = reel.move((0, "transform:scale(0);opacity:0"), (at, "transform:scale(0);opacity:0", OUT), (at + .1, "opacity:1", OUT), (at + grow, "transform:scale(1.05);opacity:1", "ease-in-out"),
                         (at + grow + .35, "transform:none;opacity:1"), (12.6, "transform:none;opacity:1"), (13.2, "transform:none;opacity:0"), (13.3, "transform:scale(0);opacity:0"), (14, "transform:scale(0);opacity:0"))
        sway = reel.move((0, f"transform:rotate(-{.7 + i * .06:.2f}deg)", "ease-in-out"), (3.4, f"transform:rotate({.9 + i * .06:.2f}deg)"), seconds=3.4, alternate=True)
        origin = f"transform-origin:{x}px {G}px"
        out = f'<g class="{rise}" style="{origin}">{down}</g>' if down else ""
        return out + f'<g class="{rise}" style="{origin}"><g class="{sway}" style="{origin};--d:-{i * .7:.1f}s">{up}</g></g>'

    def ripen(d_or_shape, k):
        return f'<g class="{reel.show(6 + k * .45, 12.6, .9)}" style="--d:0s" fill="{t["accent"]}" stroke="{t["accent"]}">{d_or_shape}</g>'

    def roots(x, size, y=G):
        return f'<path stroke="{t["soft"]}" stroke-width="2" d="' + "".join(f"M{x} {y}q{n(dx * size * .3)} {n(size * .3)} {n(dx * size)} {n(dy * size)}" for dx, dy in ((-.75, .55), (-.3, .95), (.25, 1), (.8, .6))) + '"/>'

    out = []
    # 0 · semilla recién enterrada
    out.append(f'<g class="{reel.show(.3, 12.6)}"><path{fill} d="M96 372c1 -13 22 -17 31 -4c3 13 -10 21 -20 17c-7 -2 -11 -6 -11 -13z"/><path stroke-width="2" d="M104 372c4 -6 11 -7 16 -3M118 385c4 8 2 14 8 20"/></g>')
    # 1 · brote
    x = 222
    out.append(plant(1, x, f'<path d="M{x} {G}C{x - 2} {G - 16} {x + 3} {G - 28} {x + 1} {G - 38}"/>' + leaf(x + 1, G - 36, 28, 32, .46) + leaf(x + 1, G - 36, 152, 30, .46), roots(x, 24)))
    # 2 · lechuga: hojas rizadas, de atrás hacia delante
    x, heads = 352, ""
    for deg, size in ((90, 74), (118, 74), (62, 74), (146, 70), (34, 70), (104, 50), (74, 48)):
        c, s = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
        p = lambda u, v, c=c, s=s, size=size: (x + size * (u * c - v * s), G - 2 + size * (u * s + v * c))
        rim = [(.22, -.13), (.5, -.3), (.74, -.36), (.95, -.24), (1.03, 0), (.95, .24), (.74, .36), (.5, .3), (.22, .13)]
        d = f"M{x} {G - 2}"
        last = (0, 0)
        for u, v in rim:
            m = ((last[0] + u) / 2 + .02, (last[1] + v) / 2 + (.09 if v > 0 or (v == 0 and last[1] > 0) else -.09))
            d += f"Q{n(p(*m)[0])} {n(p(*m)[1])} {n(p(u, v)[0])} {n(p(u, v)[1])}"
            last = (u, v)
        heads += f'<path{fill} d="{d}Z"/><path stroke-width="2" d="M{x} {G - 2}L{n(p(.72, 0)[0])} {n(p(.72, 0)[1])}M{n(p(.36, 0)[0])} {n(p(.36, 0)[1])}L{n(p(.58, .16)[0])} {n(p(.58, .16)[1])}M{n(p(.36, 0)[0])} {n(p(.36, 0)[1])}L{n(p(.58, -.16)[0])} {n(p(.58, -.16)[1])}"/>'
    out.append(plant(2, x, heads, roots(x, 34)))
    # 3 · rábano, listo: la raíz toma color
    x = 500
    bulb = f"M{x} {G + 2}C{x + 34} {G + 2} {x + 36} {G + 44} {x + 4} {G + 56}C{x + 1} {G + 74} {x + 5} {G + 86} {x - 3} {G + 100}C{x - 1} {G + 84} {x - 4} {G + 72} {x - 5} {G + 56}C{x - 36} {G + 44} {x - 33} {G + 2} {x} {G + 2}Z"
    out.append(plant(3, x, leaf(x, G, 118, 76, .24) + leaf(x, G, 60, 80, .24) + leaf(x, G, 92, 90, .24),
                     f'<path{fill} d="{bulb}"/>' + ripen(f'<path d="{bulb}"/>', 0) + f'<path stroke="{t["bg"]}" stroke-width="2.5" d="M{x - 19} {G + 26}q1 10 8 16"/>'))
    # 4 · zanahoria, todavía creciendo
    x = 640
    carrot = f"M{x - 19} {G + 5}C{x - 8} {G - 3} {x + 9} {G - 3} {x + 19} {G + 5}C{x + 18} {G + 40} {x + 8} {G + 84} {x + 1} {G + 118}C{x - 7} {G + 84} {x - 18} {G + 42} {x - 19} {G + 5}Z"
    rings = "".join(f"M{x + s * w} {G + y}h{-s * 13}" for s, w, y in ((-1, 17, 24), (1, 15, 38), (-1, 12, 54), (1, 9, 70)))
    fronds = ""
    for deg, size in ((66, 82), (90, 98), (114, 82)):
        c, s = math.cos(math.radians(deg)), -math.sin(math.radians(deg))
        d = f"M{x} {G}L{n(x + size * c)} {n(G + size * s)}"
        for u in (.38, .54, .7, .85):
            for side in (-1, 1):
                a = math.radians(deg + side * 44)
                q = size * .26 * (1.25 - u)
                px, py = x + size * u * c, G + size * u * s
                d += f"M{n(px)} {n(py)}l{n(1.5 * q * math.cos(a))} {n(-1.5 * q * math.sin(a))}"
        fronds += f'<path stroke-width="2.5" d="{d}"/>'
    out.append(plant(4, x, fronds, f'<path{fill} d="{carrot}"/><path stroke-width="2" d="{rings}"/>'))
    # 5 · guisante: sube en espiral por su tutor
    x, top = 786, G - 206
    vine = f"M{x - 5} {G}" + "".join(f"C{x + s * 22} {n(G - i * 34 - 8)} {x + s * 22} {n(G - i * 34 - 26)} {x} {n(G - i * 34 - 34)}" for i, s in ((i, 1 if i % 2 else -1) for i in range(6)))
    on = lambda y: x + (1 if int(y // 34) % 2 else -1) * 16.5 * math.sin(math.pi * (y % 34) / 34)
    pods = ""
    for y, s in ((118, 1), (150, -1)):
        px, py = round(on(y), 1), G - y
        pods += f'<path{fill} d="M{px} {py}c{s * 16} 4 {s * 24} 24 {s * 20} 50c{s * -16} -6 {s * -26} -26 {s * -20} -50z"/><path stroke-width="2" d="M{px + s * 8} {py + 16}q{s * 7} 8 {s * 8} 20"/>'
    greens = "".join(leaf(on(y), G - y, 90 - s * a, z, .44) for y, s, a, z in ((22, -1, 64, 36), (50, 1, 62, 38), (84, -1, 60, 36), (120, -1, 40, 30), (152, 1, 56, 34), (186, -1, 54, 28), (203, 1, 24, 24)))
    curl = f'<path stroke-width="2" d="M{x} {G - 204}c-6 -20 -26 -20 -24 -7c1 8 12 6 9 -1"/>'
    out.append(plant(5, x, f'<path stroke="{t["line"]}" stroke-width="4" d="M{x} {G + 24}L{x + 1} {top - 6}"/><path d="{vine}"/>{greens}{pods}{curl}', roots(x, 44)))
    # 6 · tomate con tutor: tres maduros y dos por madurar
    x = 1030
    stem = f"M{x} {G}C{x - 10} {G - 90} {x + 12} {G - 160} {x + 2} {G - 250}"
    at = lambda u: (x + 9 * math.sin(u * 6.6 + 3.2) * (1 - u * .3), G - 250 * u)
    leaves = "".join(compound(*at(u), deg, size) for u, deg, size in ((.98, 102, 44), (.9, 40, 62), (.8, 146, 70), (.66, 24, 84), (.5, 160, 88), (.32, 14, 84), (.2, 168, 72)))
    fruit = ""
    for q, (u, dx, dy, r, ripe) in enumerate(((.58, 34, 40, 19, True), (.4, -36, 40, 21, True), (.4, -8, 62, 15, False), (.24, 40, 34, 18, True), (.74, -30, 34, 13, False))):
        sx, sy = at(u)
        fx, fy = sx + dx, sy + dy
        ball = f'<path d="M{n(fx)} {n(fy - r * .86)}C{n(fx + r * 1.25)} {n(fy - r * 1.25)} {n(fx + r * 1.3)} {n(fy + r * .9)} {n(fx)} {n(fy + r)}C{n(fx - r * 1.3)} {n(fy + r * .9)} {n(fx - r * 1.25)} {n(fy - r * 1.25)} {n(fx)} {n(fy - r * .86)}Z"/>'
        shine = f'<path stroke="{t["bg"]}" stroke-width="2.5" d="M{n(fx - r * .6)} {n(fy - r * .1)}q{n(r * .05)} {n(-r * .35)} {n(r * .32)} {n(-r * .45)}"/>' if ripe else ""
        cap = f'<path stroke-width="2.5" d="M{n(sx)} {n(sy)}Q{n(fx)} {n(sy + 2)} {n(fx)} {n(fy - r * .86)}m0 0l-9 5m9 -5l9 5m-9 -5l-2 9"/>'
        fruit += f'<g{fill}>{ball}</g>' + (ripen(ball, 1 + q * .5) + f'<g class="{reel.show(6.6 + q * .22, 12.6, .9)}" style="--d:0s">{shine}</g>' if ripe else "") + cap
    out.append(plant(6, x, f'<path stroke="{t["line"]}" stroke-width="4" d="M{x + 16} {G + 30}L{x + 12} {G - 262}"/><path d="{stem}"/>{leaves}{fruit}', roots(x, 74), 1.5))

    # El cielo: el astro sube por su arco mientras crece la siembra.
    r, ox, oy = 240, 894, G
    sun = f'<circle cx="{ox}" cy="{oy - r}" r="20"/>' + '<path stroke-width="2.5" d="' + "".join(f"M{n(ox + 29 * math.cos(a))} {n(oy - r + 29 * math.sin(a))}L{n(ox + 37 * math.cos(a))} {n(oy - r + 37 * math.sin(a))}" for a in (i * math.pi / 6 for i in range(12))) + '"/>'
    moon = f'<path d="M{ox + 8} {oy - r - 25}A26 26 0 1 0 {ox + 24} {oy - r + 14}A21 21 0 1 1 {ox + 8} {oy - r - 25}Z"/>'
    climb = reel.move((0, "transform:rotate(-96deg)"), (.2, "transform:rotate(-96deg)", "cubic-bezier(.3,.2,.4,1)"), (7, "transform:none"), (12.2, "transform:rotate(3deg)", "ease-in"), (13.6, "transform:rotate(3deg);opacity:0"), (14, "transform:rotate(-96deg);opacity:0"))
    path = "".join(f"M{n(ox + r * math.cos(a))} {n(oy - r * math.sin(a))}l.1 0" for a in (math.pi - .12 - i * .098 for i in range(14)))
    sky = f'<g clip-path="url(#sky)" stroke="{t["soft"]}" stroke-width="2.5" stroke-linejoin="round"><path stroke="{t["line"]}" stroke-width="4" d="{path}"/><g class="{climb}" style="transform-origin:{ox}px {oy}px"{fill}>{sun if t["sky"] == "sol" else moon}</g></g>'

    soil = f"M-10 {G}" + "".join(f"Q{x + 40} {n(j(G, 5))} {x + 80} {n(j(G, 1.5))}" for x in range(-10, 1210, 80))
    stones = "".join(f'<path d="M{x} {y}c{a} -7 {a * 2} -5 {a * 2 + 3} 2c-3 6 {-a * 2} 6 {-a * 2 - 3} -2z"/>' for x, y, a in ((160, 432, 6), (300, 396, 5), (424, 440, 7), (566, 412, 5), (724, 448, 6), (880, 404, 6), (936, 446, 5), (1126, 390, 6), (1150, 444, 5)))
    body = (f'<path d="{soil}V480H-10Z" fill="{t["shade"]}"/>{sky}<g fill="none" stroke="{t["ink"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
            f'<g stroke="{t["line"]}" stroke-width="2.5">{stones}</g>{"".join(out)}<path d="{soil}"/></g>'
            + lettering("Huerto", 66, 138, 62, 7, t["ink"], HAND, 15) + f'<text x="62" y="208" textLength="566" lengthAdjust="spacingAndGlyphs" class="p" fill="{t["soft"]}">Qué sembré y cuándo cosecho</text>')
    return svg("Huerto", "Un corte de la tierra dibujado a mano: semilla, brote, lechuga, rábano, zanahoria, guisante y tomate. Crecen mientras el sol recorre su arco, y solo lo que ya se puede cosechar tiene color.", t, reel, body,
               defs=f'<clipPath id="sky"><rect width="1200" height="{G}"/></clipPath>')
