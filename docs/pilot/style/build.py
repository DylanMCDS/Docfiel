"""Dibuja las portadas de ejemplo de DOC-019 en claro y en oscuro. Uso: python3 build.py"""
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).parent
NAMES = ("tamiz", "ferreteria", "huerto", "usports", "pauta", "cometa", "marea", "anden")

if __name__ == "__main__":
    for name in NAMES:
        piece = import_module(name)
        for theme in ("light", "dark"):
            (HERE / f"{name}-{theme}.svg").write_text(piece.draw(getattr(piece, theme.upper())), encoding="utf-8")
