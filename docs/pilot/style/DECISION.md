# Estilo de las piezas visuales

- **Estado:** aprobado por Dylan el 2026-12-25.
- **Comparación:** [`index.html`](index.html), con capturas en [`shots/`](shots/).
- **Guía que sale de aquí:** `plugin/skills/visuals/`.

## Qué dijo Dylan (2026-12-25)
1. Ronda 1, cuatro tonos a línea fina: "el arte creo que se puede mejorar, pero tambien agrega cierta animacion cuando se pueda para que haya movimiento y sea mas expresivo las cosas que se quieren mostrar".
2. Ronda 2, con historias en movimiento: "me gusta bastante más, pero siento que todavia puedes mejorar y hacerlo mas atractivo".
3. Ronda 3, un objeto y una letra propios por proyecto: "me gustan pero siento que pueden existir más categorias, consideras que es adaptable?".
4. Sobre la respuesta: "es que quiero que sea universal y no esté encasillado en categorias".
5. Ronda 4, ocho portadas y la guía sin categorías. A la pregunta "¿apruebas como definitivos este estilo y la guía sin categorías, o qué cambiarías?" respondió: "me gusta".

## Qué cambió por eso
- La guía no ofrece una lista de tonos. Hace cinco preguntas (letra, trazo, color, movimiento y espacio) y cada respuesta lleva su prueba en el repo.
- Lo sobrio son límites medibles, iguales para todos los proyectos.
- Se dibujaron cuatro portadas más, de proyectos sin parecido entre sí ni con los anteriores (Pauta, Andén, Cometa y Marea), para ver si la base sobria aguanta esa variedad.
- Los límites salen de medir: la tinta cubre del 10 al 15 % en estas ocho portadas, el 9 % en la portada aprobada del piloto y el 34 % en la que se descartó por parecer caricatura.

## Prueba en un repo real
Dylan pidió probar la guía en `apunta_y_paga`, un proyecto suyo y público. Cada vez la leyó una sesión nueva, sin conocer estas portadas ni la conversación. La comparación está en [`shots/prueba-apunta-y-cobra.png`](shots/prueba-apunta-y-cobra.png), con la primera arriba.

1. **Primera vez** (`/docfiel:init` completo, 6 min). La idea salió del proyecto: el letrero de mesa con su marcador. Pero dibujó las seis imágenes en un solo paso y quedaron planas; el nombre medía 520 unidades; en el tema oscuro, el letrero claro dominaba (28 % de tinta); no vio que los estilos declaran IBM Plex, y la portada no contaba que la cuenta se paga.
2. **Qué se corrigió en la guía,** sin nada de ese proyecto: un paso a la vez, las partes del objeto antes de dibujar, una segunda corrección obligatoria, nombres largos en dos líneas, materiales claros en el tema oscuro, buscar la fuente declarada y comprobar que se ve el resultado.
3. **Segunda vez** (solo la portada, 6 min). Cumple los límites (nombre de 380 unidades, 18 % de tinta en claro y 14 % en oscuro) y cuenta la historia entera: se apunta a la mesa y la cuenta queda pagada entre dos.

## Lo que aún no está probado
- Es un solo repo. Los demás del piloto se comprueban en DOC-015.
- Seis de los ocho proyectos de ejemplo son ficticios: su evidencia está inventada para el ejemplo.

## Cómo se rehace
`python3 build.py` dibuja los SVG y `python3 shots.py CARPETA_TEMPORAL` los comprueba y los captura. El avatar de USports sale de su modelo 3D (`origin/main`, commit `ed901b05`) con los scripts de [`avatar/`](avatar/).
