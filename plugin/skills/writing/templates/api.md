# Template: API

The reader wants to make a first request. Get them there before explaining the design.

## README sections, in order

| ID | Heading (en / es) | Facts it needs | Include | Omit |
|---|---|---|---|---|
| `cover` | none | name, purpose, visual identity | Always | Never |
| `intro` | none | what it offers, who calls it, up to 3 badges | Always: one sentence with the resource it manages and what for | Omit who calls it if the repo does not show it |
| `flow` | How it works / Cómo funciona | the path of a request through real parts | A request crosses 3 or more parts: queue, worker, outside service | It only reads and writes a database |
| `install` | Installation / Instalación | runtime and version, package manager, dependencies, database, migrations | Always | Never; what is unknown gets a pending note |
| `configuration` | Configuration / Configuración | environment variable names, where they are read, declared defaults | The code reads at least one variable | It reads none, or `docs/configuration.md` exists: leave one line and the link inside `install` |
| `run` | Start the server / Iniciar el servidor | start command, declared port | There is a start command | Merge into `install` if it is a single command |
| `first-request` | Your first request / Tu primera petición | one real route, its method, required parameters and authentication | A route can be called with what the README has explained | Every route needs data or permissions the reader cannot obtain yet; say which |
| `endpoints` | Endpoints / Endpoints | method, route, purpose, file and line | There are about 8 or fewer | There are more: one line and a link to `docs/api.md` |
| `authentication` | Authentication / Autenticación | mechanism, header or cookie, how to get access | The code checks identity in some route | It checks none; mention that in the report, not as a feature |
| `errors` | Errors / Errores | codes and format defined in code | There is a common format of its own | It uses the framework's default errors |
| `tests` | Tests / Pruebas | test command | The command is declared | There is none; do not promise coverage |
| `deployment` | Deployment / Despliegue | platform files, workflow | The repo has deployment files | It has none. Do not suggest a platform |
| `license` | License / Licencia | license file | The file exists | It does not; mention it in the report |

## In `docs/`
- `api.md`: with more than about 8 endpoints. Group by resource; for each endpoint give method, route, parameters, body, response and errors, only as the code defines them.
- `architecture.md`: if there are queues, workers or several services. Omit it for one process and one database.
- If the project generates its own reference (an OpenAPI file or route), link to it and do not write a copy.

## Shape of a request
```markdown
{method and real route, with the declared local address}
{required headers, with placeholders such as YOUR_TOKEN}
{body with the fields the schema requires}
```
Describe the response from its schema: fields and types. Show a response body only if the repo proves it came from a real run, such as a recorded fixture, and say where it comes from.

## Common mistakes
- Inventing a plausible JSON response.
- Listing internal, health or debug routes as part of the public API.
- Omitting that a route needs authentication.
- Giving a production address that is not in the repo.
