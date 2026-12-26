"""Dibuja los ejemplos de tono de DOC-019 en claro y en oscuro. Uso: python3 build.py"""
from pathlib import Path

import expresivo
import personal
import tecnico
import trabajo

HERE = Path(__file__).parent

if __name__ == "__main__":
    for piece in (tecnico, trabajo, personal, expresivo):
        for theme in ("light", "dark"):
            drawing = piece.draw(getattr(piece, theme.upper()))
            (HERE / f"{piece.__name__}-{theme}.svg").write_text(drawing, encoding="utf-8")
