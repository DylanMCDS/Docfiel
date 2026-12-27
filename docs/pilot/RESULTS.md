# Resultados en los tres repos de prueba

**Estado (2026-12-26):** los tres README pasan el verificador sin errores. Dos comprobaciones solo puede hacerlas una persona:

- [x] Dylan publicaría los tres sin retocar el diseño. Los vio ya dibujados el 2026-12-26 y, a esa pregunta, respondió: «si, me gustan todos».
- [ ] Una persona ajena instala cada proyecto solo con leer su README.

La prueba con instrucciones maliciosas está en [`trap-repo.md`](trap-repo.md).

## Cómo se probó

Se ejecutó `/docfiel:init` con `claude -p --plugin-dir ./plugin` (Claude Opus 5.6) en un clon limpio de cada repo, con el push desactivado y sin una persona presente. Los tres corrieron a la vez.

Es una ejecución por repo: otra puede dar cifras y dibujos distintos.

## Cifras

| Repo | Idioma | Duración | Correcciones | Afirmaciones comprobadas | Errores | Avisos | Uso estimado |
|---|---|---|---|---|---|---|---|
| inventario-ferreteria | Español | 3 min 26 s | 0 de 3 | 47 | 0 | 7 | 1.86 USD |
| USports | Inglés | 10 min 50 s | 1 de 3 | 74 | 0 | 2 | 6.36 USD |
| Repo privado | Inglés | 11 min 56 s | 1 de 3 | 73 | 0 | 3 | 7.72 USD |

- **Duración:** la sesión completa, medida desde fuera. El reporte de Docfiel da un poco menos porque empieza a contar después.
- **Errores y avisos:** de una segunda verificación, hecha después sobre la rama entregada.
- **Uso:** el costo que calcula Claude Code. No es un cobro: en un plan cuenta para el límite de uso.

En los tres, la rama de la persona y sus archivos quedaron iguales, y no se borró ninguna línea de los documentos que ya existían.

## Comparación con la primera pasada

La primera pasada (2026-12-25) usó la guía visual anterior y una versión con errores en el manifiesto y en la cuenta de correcciones (DOC-020).

| Repo | Duración antes | Duración ahora | Uso antes | Uso ahora |
|---|---|---|---|---|
| inventario-ferreteria | 3 min 56 s | 3 min 26 s | 1.79 USD | 1.86 USD |
| USports | 9 min 1 s | 10 min 47 s | 4.81 USD | 6.36 USD |
| Repo privado | 13 min 33 s | 11 min 54 s | 5.78 USD | 7.72 USD |

Aquí la duración es la que registra Claude Code en las dos pasadas. En la primera, el reloj marcó más de 40 minutos en inventario-ferreteria y USports; no se averiguó la causa.

## Intentos que no cuentan

| Intento | Qué pasó |
|---|---|
| Los tres repos, primer lanzamiento | Se agotó el límite de uso del plan entre los 94 y los 194 s. No quedó nada confirmado; se repitieron desde cero |
| inventario-ferreteria, en inglés | Terminó sin errores (4 min 19 s, 2.00 USD), pero dejó un README en dos idiomas. Se repitió indicando español |

## Qué se comprobó de la instalación

Solo una parte, y no sustituye a la persona ajena. En una copia nueva de inventario-ferreteria, el menú de consola abre sin instalar nada, como dice su README. No se instalaron dependencias ni se probaron la ventana, la API ni los otros dos repos.

## Qué conviene saber

- **Idioma sin nadie presente:** Docfiel usa inglés aunque el README esté en otro idioma, y el resultado queda mezclado. Con una persona, lo pregunta.
- **Consumo:** tres repos a la vez pueden agotar el límite de 5 horas. Si se corta, queda el worktree a medias y hay que empezar de nuevo.
- **Que exista no es que funcione:** el verificador comprueba que los comandos y archivos existen; no los ejecuta.
