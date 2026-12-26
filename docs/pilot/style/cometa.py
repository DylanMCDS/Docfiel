"""Cometa, juego infantil ficticio: las letras vuelan hasta la cola y, al completar la palabra, aparece lo que nombra."""
import math

from kit import GRAVITY, HAND, OUT, SOFT, Reel, lettering, n, svg

LIGHT = {"bg": "#f4f7fb", "ink": "#22304a", "soft": "#5a6880", "line": "#b9c5d6", "shade": "#e6edf6", "paper": "#ffffff", "red": "#e2463f", "yellow": "#f3b72f", "blue": "#3c86cf"}
DARK = {"bg": "#121927", "ink": "#e9eef8", "soft": "#9aa8c0", "line": "#3f4d66", "shade": "#1c2537", "paper": "#1c2537", "red": "#f0635a", "yellow": "#f5c451", "blue": "#5da2e6"}


def draw(t):
    reel, end = Reel(14), 14
    breeze = lambda deg, s: reel.move((0, f"transform:rotate(-{deg}deg)", "ease-in-out"), (s, f"transform:rotate({deg}deg)"), seconds=s, alternate=True)
    # La cometa: cuatro paños a color. Es el único detalle con más de un color.
    kx, ky = 236, 150
    top, right, low, left_ = (kx - 38, ky - 104), (kx + 88, ky - 34), (kx + 62, ky + 112), (kx - 82, ky + 26)
    mid = (kx + 6, ky - 4)
    tri = lambda a, b, c, d="": f'<path{d} d="M{a[0]} {a[1]}Q{(a[0] + b[0]) / 2 + 2:.0f} {(a[1] + b[1]) / 2 + 3:.0f} {b[0]} {b[1]}L{c[0]} {c[1]}Z"/>'
    kite = (tri(top, right, mid, f' fill="{t["red"]}"') + tri(right, low, mid, f' fill="{t["yellow"]}"') + tri(low, left_, mid, f' fill="{t["blue"]}"') + tri(left_, top, mid, f' fill="{t["paper"]}"')
            + f'<path stroke-width="2" d="M{left_[0] + 24} {left_[1] - 16}l34 -10M{left_[0] + 26} {left_[1] - 40}l40 -10M{left_[0] + 38} {left_[1] - 66}l28 -8"/>')
    # La cola, desde la punta de abajo hacia la derecha.
    tail = lambda x: low[1] - 142 * (1 - math.exp(-(x - low[0]) / 78)) + 16 * math.sin((x - low[0]) / 74)
    cord = f"M{low[0]} {low[1]}" + "".join(f"L{x} {n(tail(x))}" for x in range(low[0] + 12, 866, 12))
    flags = ""
    for i, letter in enumerate("NUBE"):
        x = 420 + i * 122
        y, tilt, s = tail(x), (-7, 5, -4, 8)[i], .9 + i * 1.25
        d = (f'<path d="M{x} {n(y)}v9"/><g transform="rotate({tilt} {x} {n(y)})"><path fill="{t["paper"]}" d="M{x - 38} {n(y + 9)}q38 5 77 -1q-3 40 1 80q-40 -4 -79 1q4 -40 1 -80z"/>'
             + lettering(letter, x - 19, y + 72, 32, 5.5, t["ink"], HAND) + "</g>")
        # Cada letra entra con el viento, se pasa un poco y se engancha.
        c = reel.move((0, "transform:translate(-560px,190px) rotate(-70deg);opacity:0"), (s, "transform:translate(-560px,190px) rotate(-70deg);opacity:0"), (s + .08, "opacity:1;transform:translate(-540px,190px) rotate(-68deg)", OUT), (s + .7, "transform:translate(-170px,120px) rotate(24deg)", "ease-in-out"),
                      (s + 1.2, "transform:translate(8px,-9px) rotate(-8deg)", "ease-in-out"), (s + 1.45, "transform:none;opacity:1"), (12, "transform:none;opacity:1", GRAVITY), (12.8 + i * .1, f"transform:translate({260 + i * 40}px,-130px) rotate(50deg);opacity:0"), (end, "transform:translate(-560px,190px) rotate(-70deg);opacity:0"))
        flags += f'<g class="{c}" style="transform-origin:{x}px {n(y + 40)}px"><g class="{breeze(3.5, 2.2)}" style="transform-origin:{x}px {n(y)}px;--d:-{i * .55:.2f}s">{d}</g></g>'
    # La palabra completa dibuja su nube.
    cloud = "M946 176C912 176 902 136 936 126C930 88 976 70 1000 92C1016 56 1076 58 1084 98C1122 92 1140 134 1114 156C1104 176 1084 176 1066 176Z"
    seal = reel.move((0, "stroke-dashoffset:1;opacity:0"), (6.3, "stroke-dashoffset:1;opacity:0"), (6.35, "stroke-dashoffset:1;opacity:1", SOFT), (7.8, "stroke-dashoffset:0;opacity:1"), (12, "stroke-dashoffset:0;opacity:1"), (12.5, "stroke-dashoffset:0;opacity:0"), (end, "stroke-dashoffset:1;opacity:0"))
    fill = reel.show(7.3, 12, .6)
    float_ = reel.move((0, "transform:translateX(-7px)", "ease-in-out"), (4, "transform:translateX(7px)"), seconds=4, alternate=True)
    sky = f'<g class="{float_}"><path class="{fill}" fill="{t["paper"]}" stroke="none" d="{cloud}"/><path class="{seal}" pathLength="1" stroke-dasharray="1" d="{cloud}"/><g class="{fill}" stroke-width="2.5"><path d="M984 134q6 -8 12 0M1040 134q6 -8 12 0M1006 146q12 11 24 0"/></g></g>'
    gust = ""
    for i, (x, y, w) in enumerate(((40, 330, 130), (330, 318, 150), (520, 402, 100))):
        c = reel.move((0, "stroke-dashoffset:1.02;opacity:0"), (.1, "stroke-dashoffset:1.02;opacity:1"), (1.4, "stroke-dashoffset:0;opacity:1"), (2.2, "stroke-dashoffset:0;opacity:0"), (4.7, "stroke-dashoffset:1.02;opacity:0"), seconds=4.7)
        gust += f'<path class="{c}" style="--d:{i * 1.3 - 4:.1f}s" pathLength="1" stroke-dasharray="1 1.1" d="M{x} {y}q{w // 2} -12 {w} -2c24 2 26 -26 8 -26c-12 0 -12 14 -2 15"/>'
    fly = reel.move((0, "transform:translate(-5px,4px) rotate(-2deg)", "ease-in-out"), (3, "transform:translate(6px,-6px) rotate(1.6deg)"), seconds=3, alternate=True)
    hill = "M-10 474C110 456 250 446 380 458C460 466 540 474 640 492H-10Z"
    body = (f'<path fill="{t["shade"]}" d="{hill}"/><g stroke="{t["line"]}">{gust}</g>{sky}'
            f'<g class="{fly}" style="transform-origin:163px 356px"><path stroke-width="2" d="M{mid[0]} {mid[1]}C{mid[0] - 6} {mid[1] + 120} 214 300 163 356"/><path d="{cord}"/>{kite}{flags}</g>'
            # Quien la vuela, de espaldas y mirando arriba: pequeño, con una sola prenda a color.
            f'<path d="M126 442l-4 32M140 442l5 32"/><path fill="{t["red"]}" d="M120 402q13 -8 26 0l6 42h-37z"/><path d="M144 404Q158 392 163 356M121 406q-12 12 -10 28"/><circle fill="{t["bg"]}" cx="134" cy="384" r="15"/><path stroke-width="2.5" d="M120 379q14 -20 28 -1q-12 6 -28 1z" fill="{t["ink"]}"/>')
    return svg("Cometa", "Una cometa de colores vuela atada a una mano. Cuatro letras llegan con el viento, se enganchan en su cola y forman la palabra NUBE; entonces se dibuja una nube sonriente.", t, reel,
               f'<g fill="none" stroke="{t["ink"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">{body}</g>' + lettering("Cometa", 660, 366, 68, 8, t["ink"], HAND, 14)
               + f'<text x="656" y="438" textLength="470" lengthAdjust="spacingAndGlyphs" class="p" fill="{t["soft"]}">Las palabras que lees, vuelan</text>')
