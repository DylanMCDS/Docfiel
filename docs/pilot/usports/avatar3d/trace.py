"""Calca a vectores el dribleo del avatar 3D. Uso: python3 trace.py CARPETA_CON_av.js [personaje]
Necesita playwright, numpy y opencv. Escribe avatar.json, que lee build.py."""
import base64
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

out, who = Path(sys.argv[1]).resolve(), (sys.argv[2:] or ["default"])[0]
H, PERIOD, UNIQUE, COLORS = 1400, .66, 6, 22
PX = 560 / H  # la imagen mide 560 unidades de alto en el SVG
(out / "h.html").write_text('<body><script src="av.js"></script>')
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page()
    pg.goto((out / "h.html").as_uri())
    pg.wait_for_function("window.ready", timeout=15000)
    # De la mano (fase .5) al suelo (fase 1); la vuelta es la misma serie al revés.
    ts = [PERIOD * (.5 + .5 * i / (UNIQUE - 1)) for i in range(UNIQUE)]
    raw = [pg.evaluate("a => shot(...a)", [who, t, 0, H]) for t in ts]
    b.close()
imgs = [cv2.imdecode(np.frombuffer(base64.b64decode(r.split(",")[1]), np.uint8), cv2.IMREAD_UNCHANGED) for r in raw]

masks = [im[..., 3] > 127 for im in imgs]
labs = [cv2.cvtColor(cv2.bilateralFilter(im[..., :3], 9, 30, 7), cv2.COLOR_BGR2LAB) for im in imgs]
sample = np.concatenate([lab[m][::23] for lab, m in zip(labs, masks)]).astype(np.float32)
cv2.setRNGSeed(1)
_, _, cent = cv2.kmeans(sample, COLORS, None, (3, 60, .3), 4, cv2.KMEANS_PP_CENTERS)
rgb = cv2.cvtColor(cent.round().astype(np.uint8)[None], cv2.COLOR_LAB2RGB)[0]
hexes = ["#{:02x}{:02x}{:02x}".format(*tuple(int(v) for v in c)) for c in rgb]


def outline(mask, eps, area):
    d = ""
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        if cv2.contourArea(c) >= area:
            q = np.rint(cv2.approxPolyDP(c, eps, True)[:, 0] * PX * 10).astype(int)  # décimas, coordenadas relativas
            if len(q) > 2:
                d += f"M{q[0][0]} {q[0][1]}l" + " ".join(f"{x} {y}" for x, y in np.diff(q, axis=0)) + "z"
    return d


frames = []
for lab, m in zip(labs, masks):
    lbl = np.full(m.shape, 255, np.uint8)
    lbl[m] = ((lab[m][:, None].astype(np.float32) - cent[None]) ** 2).sum(-1).argmin(1)
    lbl = cv2.medianBlur(lbl, 5)
    # Las zonas minúsculas pasan a la vecina más cercana, para que no asome el color base.
    for i in range(COLORS):
        _, cc, st, _ = cv2.connectedComponentsWithStats((lbl == i).astype(np.uint8))
        lbl[(st[:, cv2.CC_STAT_AREA] < 40)[cc] & (cc > 0)] = 255
    hole = (lbl == 255) | ~m
    _, near = cv2.distanceTransformWithLabels(hole.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros(near.max() + 1, np.uint8)
    lut[near[~hole]] = lbl[~hole]
    lbl = np.where(m, lut[near], 255).astype(np.uint8)
    ids = sorted((i for i in range(COLORS) if (lbl == i).any()), key=lambda i: -(lbl == i).sum())
    # Base con el color mayor: ninguna rendija deja ver el fondo.
    layers = [[hexes[ids[0]], outline(m, 1.4, 60)]] + [[hexes[i], outline(lbl == i, 1.4, 22)] for i in ids[1:]]
    frames.append([l for l in layers if l[1]])
small = cv2.resize(masks[0].astype(np.uint8) * 255, (420, 560), interpolation=cv2.INTER_AREA)
data = {"character": who, "width": 420, "height": 560, "period": PERIOD, "frames": frames, "silhouette": outline(masks[0], 3, 200),
            "mask": ["".join("1" if v > 127 else "0" for v in row[::4]) for row in small[::4]]}
f = Path(__file__).parent / "avatar.json"
f.write_text(json.dumps(data, separators=(",", ":")))
ys, xs = np.where(small > 127)
print(f"{f.stat().st_size / 1024:.0f} KB", [sum(len(l[1]) for l in fr) // 1024 for fr in frames], "caja", xs.min(), xs.max(), ys.min(), ys.max())
