# Spec 001 · Documentar un repo desde cero (`/docfiel:init`)
- Status: approved (Dylan, 2026-12-25) · Owner: Dylan · PROJECT principles: 1, 2, 3, 4, 6, 7

## Problem
Dylan tiene varios repos con documentación ausente, desigual o desactualizada. Escribirla a mano es lento, y la generada con IA suele ser genérica y a veces incluye comandos que no existen.

## Stories
- Como dueño de un repo, quiero ejecutar un comando y recibir documentación lista para revisar.
- Como dueño de un repo, quiero un README con ilustraciones y animaciones propias de mi proyecto, para que destaque.
- Como persona que llega al repo, quiero entenderlo en segundos e instalarlo solo con leer el README.
- Como revisor, quiero saber qué se comprobó y qué no, para no confiar a ciegas.

## Acceptance criteria (EARS)
### Escaneo
- When se ejecuta `/docfiel:init`, the system shall guardar los hechos del repo en un JSON, cada uno con archivo y línea de origen.
- If no reconoce un framework o dato, the system shall registrarlo como "no detectado" y no suponerlo.
- The system shall ignorar las carpetas de herramientas ajenas al producto (`.uak/`, `.claude/`, `.agents/`, `.codex/` y similares) y no describirlas como parte del proyecto.
- If la rama no contiene código de producto, the system shall avisarlo y detenerse antes de redactar.
- If encuentra un `.env` o un secreto versionado, the system shall excluir su contenido de los hechos, documentos y reportes.

### Redacción
- When empieza `/docfiel:init`, the system shall preguntar el idioma de la documentación, con inglés como opción por defecto, y recordar la elección en ese repo.
- When termina el escaneo, the system shall elegir los documentos según el tipo de proyecto y decir por qué omite los demás.
- The system shall delimitar con marcas cada sección generada y registrar en un manifiesto los hechos de los que salió.
- If ya existe un README, the system shall conservar la información escrita a mano que siga siendo válida y mostrar en el reporte lo que propone quitar.
- If un texto escrito a mano menciona un comando, ruta o variable que se comprueba que no existe, the system shall corregirlo en un commit aparte de la rama e incluir en el reporte el texto original.

### Piezas visuales
- The system shall incluir en el README una portada SVG animada, basada en el dominio y la identidad del repo.
- Where el proyecto tiene un flujo claro, es una CLI o tiene varios componentes, the system shall añadir la pieza correspondiente.
- The system shall ofrecer cada pieza en tema claro y oscuro, con texto alternativo y respeto a `prefers-reduced-motion`.
- If un SVG no es XML válido, contiene scripts o recursos remotos, o supera el tamaño máximo, the system shall rechazarlo y devolverlo a corrección.
- If una demo de terminal muestra una salida, the system shall usar solo una salida obtenida de una ejecución real.
- When hay un navegador disponible, the system shall revisar capturas de las piezas a ancho de escritorio y de móvil; if no lo hay, el reporte shall decir "sin revisión visual".

### Verificación y corrección
- When termina la redacción, the system shall comprobar sin usar el modelo los comandos, rutas, enlaces y variables mencionados.
- If hay errores, the system shall devolverlos a Claude hasta 3 veces y marcar como pendiente lo que siga fallando.

### Entrega
- When termina, the system shall dejar los cambios en una rama aparte, sin push, con un reporte que separe "existe", "se ejecutó" y "no verificable".
- While trabaja, the system shall no modificar la rama actual ni los cambios sin guardar del usuario.

## Non-functional
- 100 % de los comandos del README existen en los 3 repos de prueba.
- ≥ 95 % de los errores sembrados detectados.
- SVG: máximo 200 KB por pieza (propuesto) y contraste de texto WCAG AA.
- Los scripts solo usan la biblioteca estándar de Python.
- Se registra el uso por repo; no hay límite de gasto en esta versión.

## Out of scope
- `update`, `check`, `batch` y abrir PR (fases 3 y 4). El manifiesto que necesitan sí entra.
- Ejecutar comandos del repo para probarlos.
- Capturar automáticamente la interfaz de la app.

## Open questions
- [x] Repos de prueba: USports (web en TypeScript y worker en Python), inventario-ferreteria (Python, sin imágenes) y un repo privado en TypeScript sin README, cuyo nombre y contenido no se publican aquí · answered by Dylan (2026-12-25)
- [x] Idioma: se pregunta al empezar, con inglés por defecto · answered by Dylan (2026-12-25)
