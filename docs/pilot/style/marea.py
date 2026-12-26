"""Marea, modelo científico ficticio: la máquina de Kelvin suma ruedas y dibuja la marea. Movimiento continuo, sin corte."""
import math

from kit import Reel, line, n, svg

LIGHT = {"bg": "#f6f7f8", "ink": "#16232e", "soft": "#566572", "line": "#bfc9d1", "shade": "#e7ebee", "accent": "#0f5f8c", "paper": "#ffffff"}
DARK = {"bg": "#0f161d", "ink": "#e5ebf0", "soft": "#93a2af", "line": "#3a4853", "shade": "#18222b", "accent": "#56b3e6", "paper": "#141d25"}
# Amplitud, vueltas por ciclo y fase de cada rueda: dos mareas casi iguales que se persiguen, una diaria y una corta.
WAVES = ((26, 5, .3), (15, 6, 1.1), (11, 3, 2.2), (6, 10, .8))
SECONDS, R = 24, 29


def height(u):
    """Cuánto baja la pluma en el instante u (0 a 1): la suma de todas las ruedas."""
    return sum(a * math.cos(2 * math.pi * k * u + p) for a, k, p in WAVES)


def wave(k, p, value):
    """Fotogramas de un movimiento circular visto de lado."""
    steps = 12 * k
    return [(SECONDS * i / steps, value(math.cos(2 * math.pi * k * i / steps + p))) for i in range(steps + 1)]


def draw(t):
    reel, x0, top, axle, body = Reel(SECONDS), 118, 74, 236, ""
    pitch, rod = 4 * R, 92
    wheel = pitch / 2 - 5
    cord = ""
    for i, (a, k, p) in enumerate(WAVES):
        x = x0 + i * pitch
        now = a * math.cos(p)  # el dibujo quieto es el instante 0
        pulley = axle - rod - now
        up = reel.move(*wave(k, p, lambda c, a=a, now=now: f"transform:translateY({n(now - a * c)}px)"))
        spin = reel.move((0, "transform:none"), (SECONDS, f"transform:rotate({360 * k}deg)"))
        teeth = "".join(f"M{n(x + wheel * math.cos(g))} {n(axle + wheel * math.sin(g))}L{n(x + (wheel + 5) * math.cos(g))} {n(axle + (wheel + 5) * math.sin(g))}" for g in (2 * math.pi * j / 40 for j in range(40)))
        spokes = "".join(f"M{n(x + 9 * math.cos(g))} {n(axle + 9 * math.sin(g))}L{n(x + (wheel - 8) * math.cos(g))} {n(axle + (wheel - 8) * math.sin(g))}" for g in (2 * math.pi * j / 5 + i for j in range(5)))
        pin = (x + a * math.sin(p), axle - a * math.cos(p))
        body += (f'<g class="{spin}" style="transform-origin:{x}px {axle}px"><circle cx="{x}" cy="{axle}" r="{n(wheel)}" fill="{t["shade"]}"/><circle cx="{x}" cy="{axle}" r="{n(wheel - 8)}" fill="{t["bg"]}" stroke-width="2"/>'
                 f'<path stroke-width="2" d="{teeth}{spokes}"/><circle cx="{x}" cy="{axle}" r="8" fill="{t["shade"]}"/><circle cx="{n(pin[0])}" cy="{n(pin[1])}" r="6" fill="{t["accent"]}" stroke="{t["bg"]}" stroke-width="2"/></g>')
        # El yugo sigue la altura del perno y sube o baja su polea.
        bar = axle - now
        body += (f'<g class="{up}"><path d="M{x - 34} {n(bar - 9)}h68M{x - 34} {n(bar + 9)}h68" stroke-width="2"/><path d="M{x} {n(bar - 9)}V{n(pulley)}" stroke-width="4" stroke="{t["soft"]}"/>'
                 f'<circle cx="{x}" cy="{n(pulley)}" r="{R}" fill="{t["bg"]}"/><circle cx="{x}" cy="{n(pulley)}" r="{R - 7}" stroke-width="1.5"/><circle cx="{x}" cy="{n(pulley)}" r="4" fill="{t["ink"]}"/></g>')
        # Los dos tramos de cuerda se estiran con ella.
        for side in (-1, 1):
            free = pulley - top
            grow = reel.move(*wave(k, p, lambda c, a=a, now=now, free=free: f"transform:scaleY({(free + now - a * c) / free:.3f})"))
            cord += f'<path class="{grow}" style="transform-origin:0 {top}px" d="M{x + side * R} {top}V{n(pulley)}"/>'
        body += f'<g><circle cx="{x + 2 * R}" cy="{top}" r="{R}" fill="{t["bg"]}"/><circle cx="{x + 2 * R}" cy="{top}" r="{R - 7}" stroke-width="1.5"/><circle cx="{x + 2 * R}" cy="{top}" r="4" fill="{t["ink"]}"/></g>'
    # La última polea reparte la cuerda en dos y lleva la pluma: por eso baja exactamente la suma.
    px, paper, mid = x0 + 4 * pitch, (322, 480), 402
    tip = mid + height(0)
    pen_y = tip - 172
    follow = [(SECONDS * i / 240, f"transform:translateY({n(height(i / 240) - height(0))}px)") for i in range(241)]
    move = reel.move(*follow)
    free = pen_y - top
    pull = reel.move(*[(SECONDS * i / 240, f"transform:scaleY({(free + height(i / 240) - height(0)) / free:.3f})") for i in range(241)])
    cord += "".join(f'<path class="{pull}" style="transform-origin:0 {top}px" d="M{px + s * R} {top}V{n(pen_y)}"/>' for s in (-1, 1))
    frame = f'<path fill="{t["shade"]}" d="M{x0 - R - 34} {top - 48}H{px + R + 34}v14H{x0 - R - 34}z"/><path stroke-width="2" d="M{x0 - R} {top - 34}V{top}M{px + R} {top - 34}V{top}' + "".join(f"M{x0 + i * pitch + 2 * R} {top - 34}V{top - R}" for i in range(4)) + '"/>'
    # El papel avanza un ciclo completo y vuelve a empezar igual: no hay corte.
    wide = 1200
    curve = line([(px - wide * i / 400, mid + height(-i / 400)) for i in range(801)])
    roll = reel.move((0, "transform:none"), (SECONDS, f"transform:translateX(-{wide}px)"))
    ahead = line([(px + wide * i / 400, mid + height(i / 400)) for i in range(401)])
    ticks = "".join(f"M{x} {paper[0]}v{14 if j % 4 else 26}" for j, x in enumerate(range(0, 2401, 50)))
    sheet = (f'<rect x="-4" y="{paper[0]}" width="1208" height="{paper[1] - paper[0] + 8}" fill="{t["paper"]}" stroke-width="2"/><path stroke="{t["line"]}" stroke-width="2" d="M0 {mid}H1200"/><g class="{roll}" stroke="{t["line"]}" stroke-width="2"><path d="{ticks}"/></g>'
             f'<g clip-path="url(#past)"><g class="{roll}" stroke="{t["accent"]}" stroke-width="4"><path d="{curve}"/><path d="{ahead}"/></g></g>')
    pen = (f'<g class="{move}"><path stroke-width="4" stroke="{t["soft"]}" d="M{px} {n(pen_y)}V{n(tip - 26)}"/><circle cx="{px}" cy="{n(pen_y)}" r="{R}" fill="{t["bg"]}"/><circle cx="{px}" cy="{n(pen_y)}" r="{R - 7}" stroke-width="1.5"/><circle cx="{px}" cy="{n(pen_y)}" r="4" fill="{t["ink"]}"/>'
           f'<path fill="{t["bg"]}" d="M{px - 9} {n(tip - 50)}h18v24l-9 24l-9 -24z"/><circle cx="{px}" cy="{n(tip)}" r="6" fill="{t["accent"]}" stroke="none"/></g>')
    serif = 'Georgia,"Times New Roman",serif'
    return svg("Marea", "Una máquina de predecir mareas a línea fina: cuatro ruedas dentadas suben y bajan poleas unidas por una cuerda, y una pluma suma sus movimientos y dibuja la curva de la marea en un papel que avanza.", t, reel,
               f'<g fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">{sheet}{frame}<g stroke="{t["ink"]}" stroke-width="2">{cord}</g>{body}{pen}</g>'
               f'<text x="744" y="152" textLength="330" lengthAdjust="spacingAndGlyphs" class="n" fill="{t["ink"]}">Marea</text><text x="748" y="222" textLength="388" lengthAdjust="spacingAndGlyphs" class="q" fill="{t["soft"]}">La suma que mueve el mar</text>',
               css=f".n{{font:400 128px {serif}}}.q{{font:italic 400 44px {serif}}}", defs=f'<clipPath id="past"><rect width="{px}" height="480"/></clipPath>')
