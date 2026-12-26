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

## Lo que aún no está probado
- La guía aún no se ha usado en un repo real. Las ocho portadas se dibujaron antes de escribirla, y las hizo el mismo agente. Que otro llegue a este nivel solo con leerla se comprueba en DOC-015.
- Seis de los ocho proyectos son ficticios: su evidencia está inventada para el ejemplo.

## Cómo se rehace
`python3 build.py` dibuja los SVG y `python3 shots.py CARPETA_TEMPORAL` los comprueba y los captura. El avatar de USports sale de su modelo 3D (`origin/main`, commit `ed901b05`) con los scripts de [`avatar/`](avatar/).
