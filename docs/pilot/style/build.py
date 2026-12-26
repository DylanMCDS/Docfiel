"""Dibuja los ejemplos de tono de DOC-019. Uso: python3 build.py"""
import json
import math
import random
from pathlib import Path

HERE = Path(__file__).parent
AVATAR = Path(__file__).resolve().parents[1] / "usports" / "avatar3d" / "avatar.json"
SANS = 'system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'

# Una sola pasada: el dibujo termina en su estado final y se queda quieto.
MOTION = """@media (prefers-reduced-motion:no-preference){
.f{animation:f .8s ease-out both}.w{stroke-dasharray:1;animation:w 1.6s cubic-bezier(.5,0,.2,1) both}
@keyframes f{from{opacity:0}to{opacity:1}}@keyframes w{from{stroke-dashoffset:1;opacity:0}5%{opacity:1}to{stroke-dashoffset:0}}
*{animation-delay:calc(var(--d,0s) - var(--t,0s))!important}
}"""


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def svg(title, desc, css, t, body, h=480):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {h}" role="img" aria-labelledby="t d">
<title id="t">{title}</title>
<desc id="d">{desc}</desc>
<style>{css}
{MOTION}</style>
<rect width="1200" height="{h}" rx="12" fill="{t['bg']}"/>
{body}
</svg>
"""


def tecnico(t):
    """Biblioteca ficticia: de catorce líneas de log quedan tres, y pasan al otro lado."""
    rnd = random.Random(4)
    out, kept = [], 0
    for i in range(14):
        x, y, spans = 64, 58 + i * 28, []
        while x < 440:
            w = rnd.choice((36, 60, 84, 120))
            spans.append((x, min(x + w, 500)))
            x += w + 16
        line = lambda dx, y: "".join(f"M{p + dx} {y}H{q + dx}" for p, q in spans)
        out.append(f'<path d="{line(0, y)}" stroke="{t["line"]}" stroke-width="3"/>')
        if i in (3, 8, 11):
            ky = 58 + kept * 28
            out.append(f'<g class="f" style="--d:{.4 + kept * .3:.1f}s"><path d="{line(0, y)}" stroke="{t["ink"]}" stroke-width="3"/><path d="M36 {y}H48M592 {ky}H604" stroke="{t["accent"]}" stroke-width="4"/><path d="{line(556, ky)}" stroke="{t["ink"]}" stroke-width="3"/></g>')
            kept += 1
    css = f".n{{font:500 80px {MONO};letter-spacing:-2px}}.p{{font:400 44px {SANS}}}"
    return svg("tamiz", "Catorce líneas de un registro a la izquierda; a la derecha quedan solo tres, cada una con una marca de color.", css, t,
               f'<g fill="none">{"".join(out)}</g><text x="616" y="358" class="n" fill="{t["ink"]}">tamiz</text><text x="620" y="422" class="p" fill="{t["soft"]}">Las líneas que importan</text>')


def trabajo(t):
    """Ferretería: la portada que Dylan aprobó en el piloto, con la frase a 44."""
    out = []
    for c, count in enumerate((6, 6, 5, 5, 4, 3, 3, 2)):
        x = 594 + c * 74
        for r in range(6):
            y, low = 386 - r * 56, c == 7
            if r >= count and not low:
                continue
            hexa = "M" + "L".join(f"{n(x + 29 * math.cos(a * math.pi / 3))} {n(y + 29 * math.sin(a * math.pi / 3))}" for a in range(6)) + "Z"
            d = f'class="f" style="--d:{c * .16 + r * .03:.2f}s"'
            if r >= count:
                out.append(f'<path {d} d="{hexa}" stroke="{t["accent"]}" stroke-width="2.5" stroke-dasharray="6 5"/>')
                continue
            fill, ring = (t["accent"], t["bg"]) if low else ("none", t["ink"])
            out.append(f'<g {d} stroke="{ring}" stroke-width="2.5"><path d="{hexa}" fill="{fill}" stroke="{t["accent"] if low else ring}"/><circle cx="{x}" cy="{y}" r="11"/></g>')
    css = f".n{{font:600 88px {SANS};letter-spacing:-3px}}.p{{font:400 44px {SANS};letter-spacing:-.4px}}"
    return svg("Ferretería, control de inventario", "Columnas de tuercas en línea fina que bajan con cada venta. La última queda bajo el mínimo, en color, y los contornos punteados son las que hay que pedir.", css, t,
               f'<text x="64" y="352" class="n" fill="{t["ink"]}">Ferretería</text><text x="66" y="414" class="p" fill="{t["soft"]}">Control de inventario</text>'
               f'<g fill="none" stroke="{t["soft"]}" stroke-width="2"><path stroke-dasharray="26 6 4 6" d="M540 302H1160"/><path d="M564 416H1142" stroke="{t["line"]}"/></g><g fill="none" stroke-linejoin="round">{"".join(out)}</g>')


def personal(t):
    """Huerto ficticio: la misma planta, semana a semana, sobre una línea de tierra a mano."""
    rnd = random.Random(11)
    j = lambda v, a=2.5: n(v + rnd.uniform(-a, a))
    soil = "M64 384" + "".join(f"Q{x + 45} {j(384, 7)} {x + 90} {j(384, 2)}" for x in range(64, 1100, 90))
    plants = []
    for i, (x, h) in enumerate(((130, 0), (315, 34), (500, 82), (700, 112), (880, 186), (1060, 236))):
        d = f"--d:{.5 + i * .35:.2f}s"
        if not h:
            plants.append(f'<path class="w" style="{d}" pathLength="1" d="M{x - 10} 412q10 -13 20 0q-9 12 -20 0z"/>')
            continue
        top, lean = 384 - h, 8 if i % 2 else -8
        p = [f'<path class="w" style="{d}" pathLength="1" d="M{x} 384Q{x + lean} {384 - h // 2} {x + lean // 2} {top}"/>']
        for q in range(1, 2 + h // 44):
            y, s = 384 - q * h / (1 + h // 44), (1 if q % 2 else -1)
            L = 24 + h * .13
            p.append(f'<path class="w" style="{d}" pathLength="1" d="M{x + lean // 2} {n(y)}q{j(s * L * .4)} {j(-L * .75)} {n(s * L)} {j(-L * .5)}q{j(-s * L * .3)} {j(L * .65)} {n(-s * L)} {n(L * .5)}"/>')
        plants.append("".join(p))
    fruit = "".join(f'<circle class="f" style="--d:2.8s" cx="{x}" cy="{y}" r="{r}" fill="{t["accent"]}" stroke="none"/>' for x, y, r in ((1032, 268, 15), (1094, 226, 17), (1030, 196, 13)))
    css = f".n{{font:500 88px {SANS};letter-spacing:-2px}}.p{{font:400 44px {SANS}}}"
    return svg("Huerto", "Una planta dibujada a mano crece de semilla a fruto a lo largo de una línea de tierra. Solo los frutos tienen color.", css, t,
               f'<text x="64" y="136" class="n" fill="{t["ink"]}">Huerto</text><text x="66" y="200" class="p" fill="{t["soft"]}">Qué sembré y cuándo cosecho</text>'
               f'<g fill="none" stroke="{t["ink"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="{soil}" stroke="{t["soft"]}"/>{"".join(plants)}{fruit}</g>')


def expresivo(t):
    """USports: la cancha en planta y, en el círculo central, el avatar real como único detalle a color."""
    av = json.loads(AVATAR.read_text())
    figure = "".join(f'<path fill="{c}" stroke="{c}" d="{d}"/>' for c, d in av["frames"][0])
    k = .37
    side = "M64 96H190A104 104 0 0 1 190 304H64M64 148H164V252H64M164 148A52 52 0 0 1 164 252"
    court = f'<path d="M64 40H1136V360H64Z"/><path d="M600 40V360"/><circle cx="600" cy="200" r="118"/><path d="{side}"/><path d="{side}" transform="matrix(-1 0 0 1 1200 0)"/><circle cx="92" cy="200" r="10"/><circle cx="1108" cy="200" r="10"/>'
    eye = lambda x, y: f"M{x} {y}h49v49h-49zM{x + 7} {y + 7}v35h35v-35zM{x + 14} {y + 14}h21v21h-21z"
    rnd = random.Random(7)
    cells = "".join(f"M{516 + c * 7} {116 + r * 7}h6v6h-6z" for r in range(24) for c in range(24)
                    if not ((c < 8 and r < 8) or (c > 15 and r < 8) or (c < 8 and r > 15)) and rnd.random() < .42)
    css = f".n{{font:700 88px {SANS};letter-spacing:-3px}}.p{{font:400 44px {SANS}}}"
    return svg("USports", "Una cancha de baloncesto en planta, a línea fina. En el círculo central, un código QR tenue y, sobre él, el avatar de quien lo escaneó.", css, t,
               f'<g fill="none" stroke="{t["soft"]}" stroke-width="2.5">{court}</g><circle cx="600" cy="200" r="116" fill="{t["bg"]}"/>'
               f'<path d="{cells}{eye(516, 116)}{eye(635, 116)}{eye(516, 235)}" fill="{t["line"]}" fill-rule="evenodd"/>'
               f'<circle class="w" style="--d:.2s" pathLength="1" cx="600" cy="200" r="118" fill="none" stroke="{t["accent"]}" stroke-width="4"/>'
               f'<g class="f" style="--d:.9s"><g transform="translate({n(600 - 224 * k)} 96) scale({k / 10})" stroke-width="5">{figure}</g></g>'
               f'<text x="64" y="452" class="n" fill="{t["ink"]}">USports</text><text x="1136" y="450" text-anchor="end" class="p" fill="{t["soft"]}">Escanea y juega</text>', 500)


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
