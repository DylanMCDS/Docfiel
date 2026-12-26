"""Calca a vectores un tiro del avatar 3D de USports.

Uso: node bundle.mjs RUTA_USPORTS/web CARPETA && python3 trace.py CARPETA
USports debe estar en el commit ed901b05 o posterior, donde el avatar ya es el cuadrado.
Necesita playwright, numpy y opencv. Escribe shot.json, que lee ../build.py.
"""
import base64
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

H, COLORS, UNITS = 1200, 16, 1300  # alto del render, colores y alto del dibujo (2.6 m)
ARMS = {"shLAbd": .05, "shRAbd": .05}
WIDE = {"hipLAbd": .12, "hipRAbd": .12, "headFwd": -.1}
POSES = [
    ("mano", {"dribble": .33}, .75),
    ("baja", {"dribble": .5}, .75),
    ("suelo", {"dribble": .66}, .75),
    ("carga", {"joints": dict(ARMS, spineFwd=.3, headFwd=-.05, hipLFwd=.8, hipRFwd=.75, kneeL=1.3, kneeR=1.25, shRFwd=.75, elR=1, shLFwd=.75, elL=1),
               "ball": {"x": 0, "y": .72, "z": .5}}, .75),
    ("sube", {"joints": dict(ARMS, spineFwd=.02, headFwd=-.12, hipLFwd=.45, hipRFwd=.4, kneeL=.8, kneeR=.75, shRFwd=1.75, elR=.7, shLFwd=1.75, elL=.7),
              "ball": {"x": 0, "y": 1.2, "z": .72}}, .75),
    ("suelta", {"joints": {"spineFwd": -.12, "headFwd": -.22, "hipLFwd": -.15, "hipRFwd": .1, "kneeL": .35, "kneeR": .2, "shRFwd": 2.15, "elR": 0, "shLFwd": 2, "elL": 0, "shLAbd": .15, "shRAbd": .15}}, .75),
    ("cae", {"joints": {"spineFwd": .05, "headFwd": -.2, "hipLFwd": .4, "hipRFwd": .35, "kneeL": .7, "kneeR": .65, "shRFwd": 2, "elR": 0, "shLFwd": 1.5, "elL": .2, "shLAbd": .15, "shRAbd": .15}}, .75),
    ("celebra", {"joints": dict(WIDE, spineFwd=-.12, hipLFwd=.05, hipRFwd=.05, kneeL=.1, kneeR=.1, shRFwd=.3, elR=.1, shLFwd=.3, elL=.1, shLAbd=2.1, shRAbd=2.1)}, .45),
    ("celebra2", {"joints": dict(WIDE, spineFwd=.05, hipLFwd=.4, hipRFwd=.4, kneeL=.75, kneeR=.75, shRFwd=.3, elR=.4, shLFwd=.3, elL=.4, shLAbd=1.75, shRAbd=1.75)}, .45),
]

out = Path(sys.argv[1]).resolve()
(out / "h.html").write_text('<body><script src="av.js"></script>')
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page()
    pg.goto((out / "h.html").as_uri())
    pg.wait_for_function("window.ready", timeout=15000)
    raw = [pg.evaluate("a => shot(...a)", [pose, yaw, H]) for _, pose, yaw in POSES]
    b.close()
imgs = [cv2.imdecode(np.frombuffer(base64.b64decode(r.split(",")[1]), np.uint8), cv2.IMREAD_UNCHANGED) for r in raw]
masks = [im[..., 3] > 127 for im in imgs]
labs = [cv2.cvtColor(cv2.bilateralFilter(im[..., :3], 9, 34, 9), cv2.COLOR_BGR2LAB) for im in imgs]
sample = np.concatenate([lab[m][::17] for lab, m in zip(labs, masks)]).astype(np.float32)
cv2.setRNGSeed(1)
_, _, cent = cv2.kmeans(sample, COLORS, None, (3, 60, .3), 4, cv2.KMEANS_PP_CENTERS)
rgb = cv2.cvtColor(cent.round().astype(np.uint8)[None], cv2.COLOR_LAB2RGB)[0]
hexes = ["#{:02x}{:02x}{:02x}".format(*tuple(int(v) for v in c)) for c in rgb]


def outline(mask, eps, area):
    d = ""
    for c in cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) >= area:
            q = np.rint(cv2.approxPolyDP(c, eps, True)[:, 0] * UNITS / H).astype(int)
            if len(q) > 2:
                d += f"M{q[0][0]} {q[0][1]}l" + " ".join(f"{x} {y}" for x, y in np.diff(q, axis=0)) + "z"
    return d


frames = {}
for (name, *_), lab, m in zip(POSES, labs, masks):
    lbl = np.full(m.shape, 255, np.uint8)
    lbl[m] = ((lab[m][:, None].astype(np.float32) - cent[None]) ** 2).sum(-1).argmin(1)
    lbl = cv2.medianBlur(lbl, 7)
    # Las zonas minúsculas pasan a la vecina más cercana, para que no asome el color base.
    for i in range(COLORS):
        _, cc, st, _ = cv2.connectedComponentsWithStats((lbl == i).astype(np.uint8))
        lbl[(st[:, cv2.CC_STAT_AREA] < 70)[cc] & (cc > 0)] = 255
    hole = (lbl == 255) | ~m
    _, near = cv2.distanceTransformWithLabels(hole.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    lut = np.zeros(near.max() + 1, np.uint8)
    lut[near[~hole]] = lbl[~hole]
    lbl = np.where(m, lut[near], 255).astype(np.uint8)
    ids = sorted((i for i in range(COLORS) if (lbl == i).any()), key=lambda i: -(lbl == i).sum())
    layers = [[hexes[ids[0]], outline(m, 1.6, 80)]] + [[hexes[i], outline(lbl == i, 1.6, 45)] for i in ids[1:]]
    frames[name] = [layer for layer in layers if layer[1]]
small = cv2.resize(masks[0].astype(np.uint8) * 255, (104, 130), interpolation=cv2.INTER_AREA)
f = Path(__file__).parent / "shot.json"
f.write_text(json.dumps({"width": UNITS * 4 // 5, "height": UNITS, "frames": frames, "mask": ["".join("1" if v > 127 else "0" for v in row) for row in small]}, separators=(",", ":")))
print(f"{f.stat().st_size / 1024:.0f} KB", {k: sum(len(x[1]) for x in v) for k, v in frames.items()})
ys, xs = np.where(masks[0])
print("caja", (xs.min(), xs.max(), ys.min(), ys.max()), "de", H)
