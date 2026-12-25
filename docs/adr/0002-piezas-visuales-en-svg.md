# ADR 0002 · Piezas visuales en SVG animado propio
- Status: proposed · Date: 2026-12-25 · Decider: Dylan

## Context
El README debe ser atractivo y propio de cada repo, verse bien en GitHub en tema claro y oscuro, y no romperse con el tiempo.

## Decision
SVG con animación CSS, guardados en el repo documentado e insertados con `<picture>`. Sin scripts, recursos remotos ni fuentes externas. El diagrama del README también es SVG; los de `docs/` van en Mermaid y, si no hay con qué compilarlos, el reporte dice "no verificado".

## Alternatives
- GIF o vídeo: pesan más, no se adaptan al tema y no se editan como texto.
- Servicios de banners: dependen de un tercero y todos los README se parecen.
- Mermaid en el README: correcto, pero sin identidad propia.

## Consequences
Piezas nítidas, ligeras y verificables con código. A cambio, la calidad depende del sistema visual (DOC-011), y las fuentes se limitan a las del sistema o a texto convertido en trazos.
