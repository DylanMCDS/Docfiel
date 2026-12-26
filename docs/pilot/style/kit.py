"""Lo común a los ejemplos: marco del SVG, línea de tiempo y letras de un solo trazo."""
import math

SANS = 'system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
GRAVITY, SOFT, OUT = "cubic-bezier(.55,0,.9,.5)", "cubic-bezier(.45,0,.2,1)", "cubic-bezier(.2,.7,.3,1)"


def n(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def line(points, close=False):
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in points) + ("Z" if close else "")


class Reel:
    """Una línea de tiempo: cada clase nace de momentos en segundos, dentro de un mismo ciclo."""

    def __init__(self, seconds):
        self.seconds, self.css, self.names = seconds, [], {}

    def move(self, *stops, seconds=None, alternate=False):
        """stops: (segundo, declaraciones[, curva hasta el siguiente]). Devuelve la clase que lo reproduce."""
        total = seconds or self.seconds
        frames = "".join(f"{n(s[0] * 100 / total)}%{{{s[1]}{f';animation-timing-function:{s[2]}' if len(s) > 2 else ''}}}" for s in stops)
        key = (frames, total, alternate)
        if key not in self.names:
            name = self.names[key] = f"a{len(self.names)}"
            self.css.append(f".{name}{{animation:{name} {n(total)}s linear infinite both{' alternate' if alternate else ''}}}@keyframes {name}{{{frames}}}")
        return self.names[key]

    def show(self, start, end, fade=.4):
        """Aparece en start y se va en end."""
        return self.move((0, "opacity:0"), (start, "opacity:0"), (start + fade, "opacity:1"), (end, "opacity:1"), (end + fade, "opacity:0"), (self.seconds, "opacity:0"))


def svg(title, desc, t, reel, body, h=480, css="", defs=""):
    """El dibujo sin animación es la escena completa; el movimiento solo existe si el lector lo admite."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<style>.p{{font:400 44px {SANS};letter-spacing:-.4px}}{css}
@media (prefers-reduced-motion:no-preference){{{"".join(reel.css)}*{{animation-delay:calc(var(--d,0s) - var(--t,0s))!important}}}}</style>
<defs><clipPath id="card"><rect width="1200" height="{h}" rx="12"/></clipPath>{defs}</defs>
<g clip-path="url(#card)"><rect width="1200" height="{h}" fill="{t['bg']}"/>
{body}</g>
</svg>
"""


# Letras de un solo trazo. La x mide 100; la línea base está en 0.
PLAIN = {
    "F": (74, "M0 0V-140H74M0 -74H62"), "H": (84, "M0 0V-140M84 -140V0M0 -72H84"),
    "a": (88, "M88 -100V0M88 -50A44 50 0 1 0 88 -49.9"), "e": (88, "M0 -52H88A44 50 0 1 0 74 -14"),
    "i": (0, "M0 0V-100"), "í": (0, "M0 0V-100M-2 -130L20 -158"),
    "m": (150, "M0 0V-100M0 -56A37.5 44 0 0 1 75 -56V0M75 -56A37.5 44 0 0 1 150 -56V0"),
    "r": (46, "M0 0V-100M0 -52Q2 -100 46 -100"), "t": (58, "M20 -140V-30Q20 0 48 0H58M0 -100H56"),
    "z": (74, "M0 -100H74L0 0H76"),
    "A": (104, "M0 0L52 -140L104 0M19 -50H85"), "P": (78, "M0 0V-140H40A38 38 0 0 1 40 -64H0"),
    "d": (88, "M88 -146V0M88 -50A44 50 0 1 0 88 -49.9"), "é": (88, "M0 -52H88A44 50 0 1 0 74 -14M36 -130L58 -158"),
    "n": (76, "M0 0V-100M0 -56A38 44 0 0 1 76 -56V0"), "u": (76, "M0 -100V-42A38 42 0 0 0 76 -42V-100M76 -42V0"),
}
HAND = {
    "H": (92, "M8 -142C4 -95 5 -45 3 3M84 -147C81 -100 82 -50 87 1M-9 -64C25 -75 60 -78 101 -73"),
    "u": (88, "M2 -95C-4 -48 0 3 34 1C60 -1 71 -42 74 -95C71 -50 73 -14 90 -3"),
    "e": (80, "M3 -46C32 -44 71 -56 68 -80C64 -106 20 -103 6 -62C-6 -20 16 4 42 2C58 0 72 -10 81 -24"),
    "r": (56, "M2 -96C6 -62 4 -30 5 1M4 -52C13 -82 34 -103 58 -90"),
    "t": (62, "M27 -141C22 -90 18 -40 27 -13C33 4 51 2 62 -8M-7 -93C18 -98 40 -100 66 -98"),
    "C": (96, "M92 -118C70 -148 30 -146 12 -112C-6 -76 -2 -26 30 -6C54 8 80 -4 96 -26"),
    "a": (90, "M74 -84C50 -108 14 -98 3 -60C-6 -24 12 4 38 1C62 -2 74 -40 78 -92C74 -50 74 -12 94 -3"),
    "m": (142, "M4 -94C7 -60 5 -30 5 1M6 -58C18 -92 44 -108 56 -84C64 -66 60 -30 61 0M62 -58C74 -92 104 -108 116 -82C124 -62 118 -20 140 -3"),
    "N": (88, "M5 2C2 -46 4 -96 6 -140C30 -96 56 -44 84 2C82 -46 82 -96 86 -142"), "U": (86, "M4 -140C-2 -80 -4 4 42 2C86 0 84 -80 82 -142"),
    "B": (76, "M6 -138C4 -92 6 -44 5 0M4 -138C50 -146 74 -128 66 -100C60 -80 36 -74 10 -74C52 -78 78 -60 74 -34C70 -6 38 2 5 1"), "E": (74, "M72 -138C48 -142 26 -140 6 -138C4 -92 4 -46 6 0C28 2 50 1 74 -3M8 -72C28 -74 44 -74 60 -72"),
    "o": (82, "M47 -98C12 -101 -2 -66 0 -42C2 -12 22 3 44 1C74 -3 87 -36 81 -64C76 -88 60 -101 39 -96"),
}


def lettering(text, x, y, size, width, color, face=PLAIN, gap=30, cap="round"):
    """Un nombre dibujado: size es la altura de la x; width, el grosor del trazo ya en el lienzo."""
    k, at, out = size / 100, 0, ""
    for c in text:
        w, d = face[c]
        out += f'<path transform="translate({n(at)})" d="{d}"/>'
        at += w + gap
    return f'<g transform="translate({n(x)} {n(y)}) scale({k:.2f})" fill="none" stroke="{color}" stroke-width="{n(width / k)}" stroke-linecap="{cap}" stroke-linejoin="{"round" if cap == "round" else "miter"}">{out}</g>'


def ellipse(cx, cy, rx, ry, more=""):
    return f'<ellipse cx="{n(cx)}" cy="{n(cy)}" rx="{n(rx)}" ry="{n(ry)}"{more}/>'


def polar(r, deg, k=1.0):
    a = math.radians(deg)
    return r * math.cos(a), r * math.sin(a) * k
