# Template: project with several components

The reader needs the whole picture before any part. The root README explains how the parts fit and gets everything running; the details of each part live with that part.

## README sections, in order

| ID | Heading (en / es) | Facts it needs | Include | Omit |
|---|---|---|---|---|
| `cover` | none | name, purpose, visual identity | Always | Never |
| `intro` | none | what the whole achieves, audience, up to 3 badges | Always: one sentence about the product, not its parts | Omit the audience if the repo does not show it |
| `screenshots` | Screenshots / Capturas | image files of the interface | Some component has an interface and there are current images | No component has an interface. If one does and there are no images, leave a pending note |
| `architecture` | How it fits together / Cómo encaja todo | components and the connections found in code or configuration | Always, with one sentence per connection: who calls whom and what for | Never the section; omit any connection you cannot trace |
| `flow` | How it works / Cómo funciona | the path of the user or the data through the components | One clear path of 3 or more steps | The connections in `architecture` already tell it |
| `components` | Components / Componentes | folder, role, language, link to its README | Always, as a table with one row per component | Omit rows for folders that nobody runs. Shared schemas, contracts or migrations get a sentence in `architecture`; tooling gets nothing |
| `install` | Installation / Instalación | runtimes and versions of every component, package managers, shared services | Always, in the order in which they must be prepared | Never; what is unknown gets a pending note |
| `run` | Run everything / Ejecutar todo | a joint command, or one per component; declared ports | Always; say how many terminals it needs if there is no joint command | Never; if a component's command is unknown, a pending note |
| `run-one` | Work on one part / Trabajar en una parte | which components start without the rest | At least one can run alone | They all need each other |
| `configuration` | Configuration / Configuración | variable names by component, which ones must match | Some component reads variables; add a column with the component | None reads any, or `docs/configuration.md` exists: leave one line and the link inside `install` |
| `tests` | Tests / Pruebas | test command of each component | At least one is declared | There are none |
| `deployment` | Deployment / Despliegue | platform files by component, required order | The repo has deployment files | It has none. Do not suggest a platform |
| `license` | License / Licencia | license files, root and by component | At least one exists; if they differ, say which applies to what | There is none; mention it in the report |

## README of each component
Classify each component as if it were a repo and use its template (`web-app`, `api`, `cli` or `library`), with these changes:
- No cover, badges or license, unless it is published on its own.
- A background worker or scheduled job uses `cli`: replace `usage` with what triggers it, what it reads and what it leaves behind. If it is started by requests from another component, use `api`.
- Its intro says what role it has in the whole and links to the root README.
- Do not repeat shared installation: link to it.
- Omit the component README entirely if its row in the table and the root installation already say everything. Report it.

## In `docs/`
- `architecture.md`: include it when a connection needs more than one sentence: queues, shared data, order of events. Omit it if the root section is enough.
- `api.md`: for the contract between components, if the code or a schema defines it.
- `configuration.md`: when variables are shared or must match between components.

## Common mistakes
- Drawing or stating a connection because it is usual, without having found the call, the queue or the shared table.
- Explaining each part and never the whole.
- Assuming one package manager or runtime for the entire repo.
- Leaving out that a component must start before another, when the code requires it.
