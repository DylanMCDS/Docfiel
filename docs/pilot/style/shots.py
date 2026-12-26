"""Capturas y comprobaciones de los ejemplos. Uso: python3 shots.py CARPETA_TEMPORAL"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[2] / "plugin" / "scripts"))
NAMES = ("tecnico", "trabajo", "personal", "expresivo")
PAGE = {"light": "#ffffff", "dark": "#0d1117"}


def sheet(width, out):
    """Las piezas en <img>, como en GitHub, en su estado final."""
    rows = "".join(f'<div style="float:left;padding:12px;background:{PAGE[t]}"><img src="{(HERE / f"{n}-{t}.svg").as_uri()}" width="{width}" style="display:block"></div>'
                   for n in NAMES for t in PAGE)
    page = out / f"sheet-{width}.html"
    page.write_text(f'<body style="margin:0;width:{2 * width + 48}px">{rows}')
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--force-prefers-reduced-motion"])
        pg = b.new_page(viewport={"width": 2 * width + 48, "height": 600}, device_scale_factor=2 if width == 360 else 1)
        pg.goto(page.as_uri())
        pg.screenshot(path=HERE / "shots" / f"ejemplos-{width}.png", full_page=True)
        b.close()
    return f"{width} px: listo"


def frames(engine, out):
    """Cinco momentos congelados con --t, sin movimiento reducido."""
    cells = ""
    for n in NAMES:
        for s in (1.5, 3.2, 5.3, 6.6, 9):
            f = out / f"{engine}-{n}-{s}.svg"
            f.write_text((HERE / f"{n}-light.svg").read_text().replace("</style>", f"svg{{--t:{s}s}} *{{animation-play-state:paused!important}}</style>"))
            cells += f'<img src="{f.as_uri()}" width="320">'
    page = out / f"frames-{engine}.html"
    page.write_text(f'<body style="margin:0;width:1600px;font-size:0">{cells}')
    with sync_playwright() as p:
        b = getattr(p, engine).launch()
        pg = b.new_page(viewport={"width": 1600, "height": 600})
        pg.goto(page.as_uri())
        pg.wait_for_timeout(300)
        pg.screenshot(path=out / f"frames-{engine}.png", full_page=True)
        b.close()
    return f"{engine}: fotogramas listos"


def still(engine):
    """Con movimiento reducido, cada SVG abierto directamente no cambia en 1.2 s."""
    with sync_playwright() as p:
        b = getattr(p, engine).launch()
        pages = []
        for n in NAMES:
            pg = b.new_page(viewport={"width": 1200, "height": 540}, reduced_motion="reduce")
            pg.goto((HERE / f"{n}-light.svg").as_uri())
            pages.append((n, pg, pg.screenshot()))
        pages[0][1].wait_for_timeout(1200)
        moving = [n for n, pg, first in pages if pg.screenshot() != first]
        b.close()
    return f"{engine} con movimiento reducido: " + (f"SE MUEVEN {moving}" if moving else "todo quieto")


def loops():
    """El ciclo largo termina como empieza: compara el primer instante con el último, sin los bucles cortos."""
    import re
    bad = []
    for n in NAMES:
        text = (HERE / f"{n}-light.svg").read_text()
        for name, stops in re.findall(r"@keyframes (a\d+)\{((?:[\d.]+%\{[^}]*\})+)\}", text):
            if re.search(rf"animation:{name} [\d.]+s linear infinite both alternate", text):
                continue
            ends = [re.sub(r";?animation-timing-function:[^;]*(\([^)]*\))?", "", s) for p, s in re.findall(r"([\d.]+)%\{([^}]*)\}", stops) if p in ("0", "100")]
            if len(ends) != 2 or ends[0] != ends[1]:
                bad.append((n, name, ends))
    count = {n: sum(b[0] == n for b in bad) for n in NAMES}
    return f"movimientos que se reinician fuera de la vista: {count}"


def verifier(out):
    """El verificador de Docfiel sobre un documento que usa todas las piezas."""
    from docfiel.checks.visuals import check
    doc = out / "README.md"
    doc.write_text("\n\n".join(f'<picture><source media="(prefers-color-scheme: dark)" srcset="{n}-dark.svg"><source media="(prefers-color-scheme: light)" srcset="{n}-light.svg"><img src="{n}-light.svg" alt="{n}"></picture>' for n in NAMES))
    for f in HERE.glob("*.svg"):
        (out / f.name).write_text(f.read_text())
    return "\n".join(str(x) for x in check(out, [Path("README.md")], {}))


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (HERE / "shots").mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        jobs = [ex.submit(sheet, w, out) for w in (840, 360)] + [ex.submit(frames, e, out) for e in ("chromium", "webkit")] + [ex.submit(still, e) for e in ("chromium", "webkit")] + [ex.submit(loops), ex.submit(verifier, out)]
        for j in jobs:
            print(j.result())
