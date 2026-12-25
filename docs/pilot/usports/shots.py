"""Fotogramas y capturas de la comparación, en procesos paralelos. Uso: python3 shots.py CARPETA_DE_FOTOGRAMAS"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
FILES = [f"{n}-{t}.svg" for t in ("dark", "light") for n in ("fichaje", "foco", "rastro", "codigo")]


# La emulación de Playwright no llega a un SVG dentro de <img>; la opción de Chromium sí.
QUIET = ["--force-prefers-reduced-motion"]


def frames(engine, out):
    sheet = out / f"{engine}.html"
    sheet.write_text("<body style='margin:0;font-size:0'>" + "".join(f'<img src="{(HERE / f).as_uri()}" width="600">' for f in FILES))
    with sync_playwright() as p:
        b = getattr(p, engine).launch()
        pg = b.new_page(viewport={"width": 2400, "height": 560})
        pg.goto(sheet.as_uri())
        last = 0
        for ms in (300, 2100, 4500, 6000, 6250):
            pg.wait_for_timeout(ms - last)
            last = ms
            pg.screenshot(path=out / f"{engine}-{ms}.png")
        b.close()
    return f"{engine}: fotogramas listos"


def still(engine):
    """Con movimiento reducido, cada SVG abierto directamente no cambia en 1.5 s."""
    with sync_playwright() as p:
        b = getattr(p, engine).launch()
        pages = []
        for f in FILES:
            pg = b.new_page(viewport={"width": 1200, "height": 560}, reduced_motion="reduce")
            pg.goto((HERE / f).as_uri())
            pages.append(pg)
        first = [pg.screenshot() for pg in pages]
        pages[0].wait_for_timeout(1500)
        moving = [f for f, pg, a in zip(FILES, pages, first) if pg.screenshot() != a]
        b.close()
    return f"{engine} con movimiento reducido: " + (f"SE MUEVEN {moving}" if moving else "todos quietos")


def page(width, theme):
    with sync_playwright() as p:
        b = p.chromium.launch(args=QUIET)
        pg = b.new_page(viewport={"width": width, "height": 900}, color_scheme=theme, reduced_motion="reduce", device_scale_factor=2 if width == 390 else 1)
        pg.goto((HERE / "index.html").as_uri())
        pg.wait_for_timeout(300)
        over = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        pg.screenshot(path=HERE / "shots" / f"comparacion-{width}-{theme}.png", full_page=True)
        b.close()
    return f"{width} {theme}: desborde {over}px"


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (HERE / "shots").mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        jobs = [ex.submit(frames, e, out) for e in ("chromium", "webkit")]
        jobs += [ex.submit(still, e) for e in ("chromium", "webkit")]
        jobs += [ex.submit(page, w, t) for w in (1280, 390) for t in ("dark", "light")]
        for j in jobs:
            print(j.result())
