"""Pasa a contornos el nombre y la frase con las fuentes de USports (Big Shoulders Display y Manrope, OFL 1.1).

Uso, después de trace.py: python3 lettering.py CARPETA_CON_LOS_TTF. Necesita fontTools. Completa shot.json.
"""
import json
import sys
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont


def outline(file, weight, text, size, track=0, end=False):
    font = instantiateVariableFont(TTFont(file), {"wght": weight})
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), size / font["head"].unitsPerEm
    x = -sum(glyphs[cmap[ord(c)]].width * k + track for c in text) + track if end else 0
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for c in text:
        glyph = glyphs[cmap[ord(c)]]
        glyph.draw(TransformPen(pen, Transform(k, 0, 0, -k, x, 0)))
        x += glyph.width * k + track
    return pen.getCommands()


fonts, target = Path(sys.argv[1]), Path(__file__).parent / "shot.json"
data = json.loads(target.read_text())
data["name"] = outline(fonts / "BigShouldersDisplay-var.ttf", 800, "USPORTS", 104, 1.5)
data["phrase"] = outline(fonts / "Manrope-var.ttf", 500, "Escanea y juega", 42, end=True)
target.write_text(json.dumps(data, separators=(",", ":")))
