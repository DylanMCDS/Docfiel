# Portada de USports: dirección elegida

- **Elegida:** D · Fichaje (`fichaje-dark.svg`, `fichaje-light.svg`)
- **Quién y cuándo:** Dylan, 2026-12-25
- **Comparación:** [`index.html`](index.html) y capturas en [`shots/`](shots/)

## Qué dijo Dylan
1. Entre A, B y C: "me gusta la A y C, busca si puedes encontrar una combinacion atractiva".
2. Sobre la D: "me gusta la D, pero me gustaria que uses los diseños del modelado 3d del mismo proyecto".
3. Sobre la primera versión 3D: "está bueno, pero estas usando el ultimo modelo? recuero que el ultimo modelo era cuadrado y mas pequeño y cabezon".

El cambio pedido ya está aplicado. Dylan aún no ha visto el resultado con el último modelo; si pide ajustes, van en una tarea de seguimiento.

## Qué cuenta
El QR de la cancha aparece bajo el foco, sus módulos forman la silueta de quien juega y el escaneo revela su avatar botando el balón. Es el recorrido real de USports: escanear, convertirse en avatar y jugar.

## Por qué funciona (lectura del implementador, no palabras de Dylan)
- Une lo que gustó de A (el avatar bajo el foco) y de C (el QR que se transforma).
- El avatar es el del producto: el modelo `blocky` de `origin/main` de USports (commit `ed901b05`), con su animación de dribleo. Es el personaje de su landing, y su cabeza cuadrada continúa la forma de los módulos del QR.
- Quieta también se entiende: el avatar queda dentro del marco del QR.

## Qué se descartó
- **B · Rastro:** Dylan no la eligió. Es la más legible en móvil y la más fácil de llevar a otro repo.
- **A y C por separado:** cada una cuenta solo la mitad del recorrido.

## Para DOC-011
- Usar primero lo que el repo ya tiene (modelos, pantallas, colores, geometría) antes de dibujar algo nuevo.
- Leer el repo desde su rama principal remota: la copia local estaba atrasada y la primera versión salió con un modelo viejo.
- Una sola historia con principio y final, tomada de lo que hace el producto.
- El tema claro se diseña aparte: aquí, la cancha de día con sombra de sol en vez de foco.
- Texto de al menos 44 unidades en un lienzo de 1200, para que se lea a 390 px, y convertido en trazos.
- La composición final es el estado por defecto; la animación va dentro de `prefers-reduced-motion: no-preference`.
- La emulación de Playwright no llega a un SVG dentro de `<img>`: abrir el SVG directamente o usar `--force-prefers-reduced-motion` en Chromium.

## Límites
- Peso: 155 KB por tema, bajo el máximo de 200 KB; casi todo son los 6 fotogramas del avatar.
- Probado en Chromium y WebKit. Falta probarlo en Firefox y dentro de GitHub.
- El QR es un dibujo: no se puede escanear.

## Cómo regenerarla
```bash
node avatar3d/bundle.mjs RUTA_USPORTS/web /tmp/av && python3 avatar3d/trace.py /tmp/av
python3 build.py RUTA_USPORTS/worker/usports/assets && python3 shots.py /tmp/frames
```
Tipografías: Big Shoulders Display y Manrope (OFL 1.1), convertidas en trazos.
