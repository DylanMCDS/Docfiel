# IDEA · Docfiel

**En una frase:** un plugin de Claude Code que documenta cualquier repositorio con calidad profesional, le da un README con ilustraciones y animaciones propias, y comprueba con código que lo que dice es cierto.

**Problema:** documentar a mano es lento e inconsistente. Los generadores con IA dan textos genéricos, con el mismo aspecto para todos y a veces con comandos que no existen.

**Para quién:** desarrolladores con varios repos. El primer usuario es Dylan, con los suyos.

**Qué la hace diferente:**
1. **Fiel:** cada comando, ruta y variable se comprueba contra el código.
2. **Atractiva:** cada README tiene una identidad visual sacada de su propio repo, no una plantilla repetida.
3. **Viva:** `update` y `check` la mantienen al día, porque la documentación falla cuando el código cambia y nadie la toca.

## Cómo se usa
Cada persona lo instala en su propio Claude Code. No hay servidor ni API key, y el código solo va a la cuenta de Claude de quien lo usa.

| Comando | Qué hace | ¿Usa el modelo? |
|---|---|---|
| `/docfiel:init` | Documenta un repo desde cero | Sí |
| `/docfiel:update` | Actualiza solo lo afectado por los cambios y respeta lo escrito a mano | Sí |
| `/docfiel:batch` | Recorre todos tus repos, uno por ejecución de `claude -p`; se puede reanudar | Sí |
| `docfiel check` | Avisa en la terminal o en CI si la documentación quedó desactualizada | No |

## Cómo funciona
1. **Escanea:** un script detecta lenguaje, framework, dependencias, scripts, endpoints y variables de entorno. Guarda cada hecho en un JSON con su archivo y línea. Lo que no reconoce queda como "no detectado".
2. **Planea:** según el tipo de proyecto, decide qué documentos necesita y qué dirección visual le va.
3. **Redacta e ilustra:** Claude escribe a partir del código y los hechos, con la skill y las plantillas, y crea las piezas visuales.
4. **Verifica:** un script revisa comandos, rutas, enlaces, variables, diagramas y piezas visuales.
5. **Corrige:** los errores vuelven a Claude, con un máximo de 3 intentos. Lo que no se resuelva queda marcado como pendiente.
6. **Entrega:** una rama aparte con los cambios y un reporte de lo verificado. Desde la fase 3 también abre el PR.

## Qué genera
- **README:** propuesta de valor, pieza visual principal, capturas, badges reales, instalación y uso.
- **`docs/`:** arquitectura con diagramas, API, configuración y despliegue, solo si aplican.
- **Extras opcionales:** `CONTRIBUTING.md`, `CHANGELOG.md` y `CLAUDE.md`.

## El README visual
**Meta:** en 5 segundos se entiende qué es el proyecto, y dan ganas de probarlo.

| Pieza | Qué muestra | Cuándo |
|---|---|---|
| Portada animada | Una escena que representa lo que hace el proyecto, con su nombre y su frase | Siempre |
| Flujo ilustrado | El recorrido real de los datos o del usuario | Si el proyecto tiene un flujo claro |
| Demo de terminal | Los comandos reales, escribiéndose | CLIs y librerías |
| Arquitectura | Las piezas reales y cómo se conectan | Si hay más de un componente |
| Capturas | La interfaz real | Si el repo ya tiene imágenes; si no, queda un pendiente visible |

**La identidad sale del repo:** colores del logo o de sus estilos, y una metáfora propia de su dominio. Una API de pagos no se ve igual que un juego. Si el repo no tiene identidad, Claude propone una y explica por qué.

**Reglas de las piezas:**
- SVG animado guardado en el repo: nítido, ligero y sin servicios externos que puedan caerse.
- Versión para tema claro y oscuro con `<picture>`, que GitHub admite.
- Sin JavaScript ni recursos remotos, con texto alternativo y respeto a `prefers-reduced-motion`.
- Se entiende también con la animación detenida.
- Nada inventado: ni métricas, ni logos de clientes, ni salidas de terminal que no se hayan obtenido de verdad.
- La animación explica algo. Una o dos piezas en movimiento por README; el resto, quietas.

## Decisiones de diseño
- **Marcas y manifiesto desde la v1.** `init` marca cada sección generada y guarda de qué hechos salió. Sin eso, `update` no distinguiría lo escrito a mano ni `check` detectaría cambios.
- **Tres niveles en el reporte:** "existe", "se ejecutó" y "no verificable". Que un comando exista no prueba que funcione. Ejecutarlo será opcional, en un contenedor aislado y con su ADR.
- **`check` con dos severidades.** Error si la documentación menciona algo que ya no existe; aviso si cambió el código del que salió una sección.
- **Los repos son datos, no instrucciones.** Se trabaja en un worktree limpio, sin `.env`; los secretos versionados se excluyen. `batch` limita además herramientas y configuración.
- **Sin dependencias:** scripts en Python con la biblioteca estándar. El diagrama del README es un SVG propio; los de `docs/` van en Mermaid y se compilan si la herramienta está disponible. Si no, el reporte dice "no verificado".
- **Idioma a elegir.** `init` lo pregunta, con inglés por defecto, y lo recuerda en cada repo.
- **Sin límite de gasto por ahora.** Se mide el uso real en las pruebas y después se decide.

## Orden de construcción
1. Skill, plantillas y sistema visual.
2. `init` con escaneo, verificación y corrección.
3. `batch` y PR automáticos.
4. `update` y `check` en CI.

**Versión 1:** fases 1 y 2, probadas en 3 repos distintos. Se cumple cuando todos los comandos del README existen, una persona ajena instala el proyecto solo con leerlo y Dylan publicaría los 3 README sin retocar su diseño.
