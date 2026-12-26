"""Andén, cola de tareas ficticia y sin interfaz: un patio de vías visto desde arriba. La que falla vuelve y sale por otra vía."""
import math
from itertools import pairwise

from kit import PLAIN, SOFT, Reel, lettering, line, n, svg

LIGHT = {"bg": "#f7f7f5", "ink": "#22252a", "soft": "#62666d", "line": "#c8cac9", "shade": "#ebebe8", "accent": "#b3261e"}
DARK = {"bg": "#141517", "ink": "#ecedee", "soft": "#9da1a7", "line": "#43464b", "shade": "#1f2124", "accent": "#f2776c"}
LEAD, TRACKS, STOP = 124, (54, 124, 194, 264, 334), (1010, 930, 0, 890, 970)


def center(track, x):
    """La altura de la vía en x: un tramo común, una curva suave y su andén."""
    u = min(max((x - 330) / 330, 0), 1)
    return LEAD + (TRACKS[track] - LEAD) * (3 * u * u - 2 * u ** 3)


def draw(t):
    reel, end = Reel(14), 14

    def pose(track, x):
        slope = (center(track, x + 1) - center(track, x - 1)) / 2
        return x, center(track, x), math.degrees(math.atan(slope))

    # Vías: durmientes y dos rieles paralelos.
    ties, rails, seen = "", "", set()
    for track in range(5):
        for side in (-8, 8):
            pts = []
            for i in range(61):
                x = -20 + i * 21
                if track and x < 330:
                    continue
                _, y, a = pose(track, x)
                pts.append((x - side * math.sin(math.radians(a)), y + side * math.cos(math.radians(a))))
            straight = [p for i, p in enumerate(pts) if i in (0, len(pts) - 1) or not (abs(p[1] - pts[i - 1][1]) < .01 and abs(p[1] - pts[i + 1][1]) < .01)]
            rails += line(straight)
        for x in range(-10, 1220, 20):
            _, y, a = pose(track, x)
            key = (x, round(y / 7))
            if key in seen:
                continue
            seen.add(key)
            dx, dy = 15 * math.sin(math.radians(a)), 15 * math.cos(math.radians(a))
            ties += f"M{n(x + dx)} {n(y - dy)}L{n(x - dx)} {n(y + dy)}"
    slabs = "".join(f'<rect x="760" y="{(a + b) / 2 - 11:.0f}" width="460" height="22" rx="4"/>' for a, b in pairwise(TRACKS))

    def wagon(color, fill):
        """Un vagón desde arriba: techo, nervios y enganches. Su centro es el origen."""
        ribs = "".join(f"M{x} -15V15" for x in (-30, -10, 10, 30))
        return f'<g stroke="{color}"><path stroke-width="3" d="M-60 0H-49M49 0H60"/><rect x="-49" y="-19" width="98" height="38" rx="5" fill="{fill}" stroke-width="2.5"/><path stroke-width="1.5" d="{ribs}M-44 0H44"/></g>'

    def ride(*legs):
        """Tramos (vía, x inicial, x final, segundo inicial, segundo final): frena al llegar."""
        stops = []
        track, a = legs[0][0], legs[0][1]
        first = pose(track, a)
        stops.append((0, first))
        for track, a, b, s, e in legs:
            for i in range(19):
                u = i / 18
                k = 3 * u * u - 2 * u ** 3 if b < 1200 else u * u
                stops.append((s + (e - s) * u, pose(track, a + (b - a) * k)))
        return stops

    def cls(stops, home, extra=""):
        rel = lambda p: f"transform:translate({n(p[0] - home[0])}px,{n(p[1] - home[1])}px) rotate({n(p[2])}deg){extra}"
        out = [(s, rel(p)) for s, p in stops]
        out[-1] = (*out[-1], "step-end")  # ya fuera del lienzo: vuelve al principio de un salto, sin cruzarlo
        return reel.move(*out, (end, rel(stops[0][1])))

    cars = ""
    for i, track in enumerate((0, 3, 1)):
        stop, s = STOP[track], .1 + i * .95
        home = pose(track, stop)
        c = cls(ride((track, -80, stop, s, s + 2.3), (track, stop, 1300, 12.4 + i * .12, 13.6 + i * .12)), home)
        cars += f'<g transform="translate({n(home[0])} {n(home[1])})"><g class="{c}">{wagon(t["ink"], t["bg"])}</g></g>'
    # La que falla: entra en la vía 2, se marca, retrocede al tramo común y sale por la 4.
    fail, back = 900, 240
    home = pose(4, STOP[4])
    trip = ride((2, -80, fail, 2.9, 5), (2, fail, back, 5.7, 7.2), (4, back, STOP[4], 7.5, 9.3), (4, STOP[4], 1300, 12.75, 13.95))
    c = cls(trip, home)
    mark = reel.show(5.05, 13.95, .05)
    cars += f'<g transform="translate({n(home[0])} {n(home[1])})"><g class="{c}">{wagon(t["ink"], t["bg"])}<g class="{mark}">{wagon(t["accent"], t["bg"])}<path fill="{t["accent"]}" stroke="none" d="M-9 -9H9V9H-9Z"/></g></g></g>'
    # Su rastro queda a la vista: el intento, la vuelta y la salida buena.
    dots = lambda track, a, b: "".join(f"M{n(x)} {n(center(track, x))}l.1 0" for x in range(a, b, 17))
    last = reel.move((0, "transform:scaleX(0)"), (7.6, "transform:scaleX(0)", SOFT), (9.2, "transform:none"), (13.5, "transform:none", "step-end"), (end, "transform:scaleX(0)"))
    trace = (f'<g stroke="{t["accent"]}" stroke-width="5" stroke-linecap="round"><path class="{reel.show(5.7, 12.6, .5)}" d="{dots(2, 350, fail)}"/>'
             f'<g class="{reel.show(7.3, 12.6, .3)}" clip-path="url(#out)"><path d="{dots(4, 390, STOP[4] - 60)}"/></g></g>'
             f'<g class="{reel.show(5.2, 12.6, .3)}" stroke="{t["accent"]}" stroke-width="4"><path d="M{fail - 9} {TRACKS[2] - 9}l18 18m0 -18l-18 18"/></g>')
    return svg("Andén", "Un patio de vías visto desde arriba. Los vagones entran por un tramo común y cada uno sale a su vía. Uno, en color, falla en la tercera, retrocede y llega por la quinta: su recorrido queda punteado.", t, reel,
               f'<g fill="{t["shade"]}" stroke="{t["line"]}" stroke-width="2">{slabs}</g><g fill="none" stroke-linecap="butt"><path stroke="{t["line"]}" stroke-width="4" d="{ties}"/><path stroke="{t["soft"]}" stroke-width="2.5" stroke-linejoin="round" d="{rails}"/>{trace}{cars}</g>'
               + lettering("Andén", 70, 354, 66, 12, t["ink"], PLAIN, 34, "butt") + f'<text x="64" y="424" class="p" fill="{t["soft"]}">Ninguna tarea se pierde</text>',
               defs=f'<clipPath id="out"><rect class="{last}" style="transform-origin:380px 0" x="380" y="0" width="560" height="480"/></clipPath>')
