# Contrato de hechos, hallazgos y secciones · versión 1

Código: `plugin/scripts/docfiel/model.py`. Ejemplos para usar como mock: `tests/fixtures/contract/`.
Los objetos se validan al crearse y lanzan `ContractError` si no cumplen el contrato.

## Uso
```python
from docfiel.model import Fact, dumps, loads

facts = [Fact(kind="script", value="dev", file="web/package.json", line=5)]
text = dumps(Fact, facts)
assert loads(Fact, text) == facts
```

| Tipo | Documento | Clave de la lista | Ejemplo |
|---|---|---|---|
| `Fact` | hechos (temporal, no se versiona) | `facts` | `facts.json` |
| `Finding` | hallazgos | `findings` | `findings.json` |
| `Section` | `.docfiel/manifest.json` | `sections` | `manifest.json` |

Todo documento lleva `schema_version` en la raíz. Una versión desconocida o ausente se rechaza; `.docfiel/config.json` usa la misma regla con `check_schema_version`. Un documento puede llevar varias listas del contrato, por ejemplo `facts` y `findings`; cada `loads` lee la suya. Se rechaza cualquier otra clave en la raíz, y los campos desconocidos o ausentes en cada elemento.

## Reglas comunes
- `file` es una ruta relativa a la raíz del repo, con `/`, sin `.`, `..`, `//`, `\` ni letra de unidad. Esto no detecta enlaces simbólicos: quien lee o escribe el archivo resuelve la ruta.
- `line` es un entero desde 1.

## Hecho
| Campo | Regla |
|---|---|
| `id` | `kind:file:value`. Lo calcula `Fact`; no incluye la línea |
| `kind` | uno de la tabla siguiente |
| `value` | texto; `null` si `confidence` es `not_detected` |
| `file`, `line` | siempre obligatorios |
| `confidence` | `detected` o `not_detected` |

| `kind` | `value` | Ejemplo |
|---|---|---|
| `language` | nombre en minúsculas | `python`, `typescript` |
| `runtime` | nombre y versión exigida | `python>=3.11`, `node>=20` |
| `framework` | nombre en minúsculas | `fastapi`, `next` |
| `package_manager` | ejecutable | `uv`, `npm`, `pnpm` |
| `dependency` | nombre del paquete, sin versión | `fastapi`, `@types/node` |
| `script` | nombre que recibe el gestor de paquetes | `dev` en `npm run dev` |
| `command` | ejecutable que ofrece el proyecto | `docfiel` |
| `option` | opción de su CLI, con guiones | `--json` |
| `route` | método en mayúsculas y ruta | `GET /items/{id}` |
| `env_var` | solo el nombre, nunca el valor | `DATABASE_URL` |

- `not_detected` significa "se examinó `file` y no se reconoció este `kind`". La línea es la del dato no reconocido, o 1 si se examinó el archivo entero.
- El `id` no se repite en un documento. Si un dato aparece varias veces en un archivo, se registra solo la primera.
- `Fact.hash` cubre `kind`, `value`, `file` y `confidence`. Mover un hecho de línea no deja obsoleta la sección que lo usa.

## Hallazgo
| Campo | Regla |
|---|---|
| `check` | nombre del módulo que lo produce |
| `severity` | `ok`: se comprobó y es correcto · `warning`: lo decide una persona · `error`: hay que corregirlo |
| `file`, `line` | dónde está el problema; `line` es `null` si afecta a todo el archivo o el archivo falta |
| `message` | qué pasa, sin valores secretos |
| `level` | cómo se comprobó: `exists`, `executed` o `unverifiable` |

- `unverifiable` nunca lleva severidad `ok`. Un enlace externo, por ejemplo, es `warning`.
- Los `ok` se incluyen porque el reporte lista lo que se comprobó.
- `exit_code(findings)` devuelve 1 solo si hay algún `error`, así que un `warning` no provoca correcciones.

## Sección
| Campo | Regla |
|---|---|
| `id` | palabras en minúsculas unidas por guiones; es el `ID` de la marca `<!-- docfiel:begin ID -->` y no se repite en un archivo |
| `file` | documento que la contiene |
| `content_hash` | `content_hash(texto)` del texto entre las líneas de las marcas; CRLF y LF dan el mismo hash |
| `facts` | objeto con el `id` de cada hecho usado y su `hash` |

## Cambios
Añadir un `kind` es compatible. Cambiar o quitar un campo, un valor o la forma de un `id` o un hash exige subir `schema_version`.
