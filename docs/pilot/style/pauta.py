"""Pauta, app ficticia para pacientes: el pastillero de la semana y la dosis de hoy. Un solo gesto."""
from kit import GRAVITY, PLAIN, Reel, lettering, line, n, svg

LIGHT = {"bg": "#f6f8fb", "ink": "#1c2a3a", "soft": "#5b6b7d", "line": "#b7c3d0", "shade": "#e6ecf3", "accent": "#2563b0", "tint": "#d3e2f4"}
DARK = {"bg": "#111822", "ink": "#e8eef5", "soft": "#98a7b8", "line": "#3f4d5d", "shade": "#1b2532", "accent": "#6ea8ef", "tint": "#21354e"}


def draw(t):
    reel, body, today = Reel(12), "", 3
    left, cell = 72, 1056 / 7

    def at(x, v):
        """Un punto de la tapa: v va del borde de delante (0) al de la bisagra (1)."""
        return 600 + (x - 600) * (1 - .1 * v), 336 - 96 * v
    face = lambda x0, x1, v0, v1: line([at(x0, v0), at(x1, v0), at(x1, v1), at(x0, v1)], True)

    def tablet(x, y, fill):
        return (f'<path fill="{fill}" d="M{x - 23} {y}v8a23 12 0 0 0 46 0v-8"/><ellipse fill="{fill}" cx="{x}" cy="{y}" rx="23" ry="12"/><path stroke-width="2" d="M{x - 15} {y + 5}L{x + 15} {y - 5}"/>')

    def capsule(x, y, fill, other):
        return (f'<g transform="rotate(-24 {x} {y})"><path fill="{fill}" d="M{x} {y - 11}h16a11 11 0 0 1 0 22h-16z"/><path fill="{other}" d="M{x} {y - 11}h-16a11 11 0 0 0 0 22h16z"/></g>')

    body += f'<path fill="{t["shade"]}" d="M{left} 336V414Q{left} 428 {left + 14} 428H{1128 - 14}Q1128 428 1128 414V336Z"/><path fill="{t["bg"]}" d="{face(left, 1128, 0, 1)}"/>'
    for i, day in enumerate("LMXJVSD"):
        x0, x1 = left + i * cell, left + (i + 1) * cell
        mid = (x0 + x1) / 2
        if i:
            body += f'<path stroke="{t["soft"]}" stroke-width="2" d="{line([at(x0, 0), at(x0, 1)])}M{n(x0)} 336V428"/>'
        # El hueco, con su pared del fondo.
        a, b = x0 + 14, x1 - 14
        body += f'<path fill="{t["shade"]}" stroke-width="2" d="{face(a, b, .1, .9)}"/><path fill="{t["bg"]}" stroke="none" d="{line([(at(a, .1)[0] + 1.5, at(a, .1)[1] - 1.5), (at(b, .1)[0] - 1.5, at(b, .1)[1] - 1.5), (at(b, .62)[0] - 7, at(b, .62)[1]), (at(a, .62)[0] + 7, at(a, .62)[1])], True)}"/>'
        px, py = at(mid, .4)
        if i > today:
            body += f'<g stroke="{t["soft"]}" stroke-width="2">{tablet(round(px - 24), round(py - 2), t["bg"])}{capsule(round(px + 26), round(py + 4), t["bg"], t["shade"])}</g>'
        if i != today:
            body += f'<path stroke="{t["line"]}" stroke-width="2" d="{line([at(a + 16, .3), at(a + 44, .72)])}{line([at(a + 34, .3), at(a + 50, .54)])}"/>'
        body += (f'<path fill="{t["bg"]}" stroke-width="2" d="M{n(mid - 16)} 336h32v5q0 5 -5 5h-22q-5 0 -5 -5z"/>'
                 f'<text x="{n(mid)}" y="402" text-anchor="middle" class="d" fill="{t["accent"] if i == today else t["soft"]}" stroke="none">{day}</text>')
    # La tapa de hoy se abre con su muelle; el tirón hace brincar las dos pastillas, que vuelven a su sitio.
    x0, x1 = left + today * cell + 8, left + (today + 1) * cell - 8
    hinge = at(600, .94)[1]
    shut, slow = "transform:scaleY(-.86)", "cubic-bezier(.5,0,.3,1)"
    lid = reel.move((0, shut), (1, shut, "cubic-bezier(.5,0,.6,1)"), (1.7, "transform:scaleY(1.05)", "ease-in-out"), (1.95, "transform:scaleY(.97)", "ease-in-out"), (2.2, "transform:none"), (9.6, "transform:none", slow), (10.8, shut), (12, shut))
    w = at(x1, .94)[0] - 600
    body += (f'<g class="{lid}" style="transform-origin:600px {n(hinge)}px"><path fill="{t["tint"]}" fill-opacity=".75" stroke="{t["accent"]}" d="M{n(600 - w)} {n(hinge)}L{n(600 - w - 5)} {n(hinge - 82)}Q{n(600 - w - 5)} {n(hinge - 92)} {n(600 - w + 5)} {n(hinge - 92)}H{n(600 + w - 5)}Q{n(600 + w + 5)} {n(hinge - 92)} {n(600 + w + 5)} {n(hinge - 82)}L{n(600 + w)} {n(hinge)}Z"/>'
             f'<path stroke="{t["accent"]}" stroke-width="2" d="M{n(600 - w + 16)} {n(hinge - 18)}V{n(hinge - 72)}M{n(600 - w + 28)} {n(hinge - 44)}V{n(hinge - 72)}"/></g>')
    px, py = at(600, .4)
    pills = ((1.55, 34, tablet(round(px - 24), round(py - 2), t["tint"])), (1.62, 26, capsule(round(px + 26), round(py + 4), t["accent"], t["tint"])))
    for start, hop, d in pills:
        c = reel.move((0, "transform:none"), (start, "transform:none", "cubic-bezier(.1,.5,.5,1)"), (start + .26, f"transform:translateY(-{hop}px)", GRAVITY), (start + .52, "transform:none", "cubic-bezier(.1,.5,.5,1)"), (start + .62, f"transform:translateY(-{hop // 6}px)", GRAVITY), (start + .72, "transform:none"), (12, "transform:none"))
        body += f'<g class="{c}" stroke="{t["accent"]}">{d}</g>'
    return svg("Pauta", "Un pastillero semanal a línea fina. El compartimento de hoy, el jueves, se abre y muestra sus dos pastillas, en color; los días pasados están vacíos y los siguientes, llenos.", t, reel,
               f'<g fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round">{body}</g>'
               + lettering("Pauta", 74, 138, 68, 9, t["ink"], PLAIN, 32) + f'<text x="1128" y="136" text-anchor="end" class="p" fill="{t["soft"]}">Cada dosis, a su hora</text>',
               css=".d{font:500 50px system-ui,-apple-system,\"Segoe UI\",Roboto,\"Helvetica Neue\",Arial,sans-serif}")
