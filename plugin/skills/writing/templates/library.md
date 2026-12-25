# Template: library

The reader is deciding whether to depend on it. Show a small, complete example as soon as possible.

## README sections, in order

| ID | Heading (en / es) | Facts it needs | Include | Omit |
|---|---|---|---|---|
| `cover` | none | name, purpose, visual identity | Always | Never |
| `intro` | none | the problem it solves, language, up to 3 badges | Always: one sentence with what it lets the reader's code do | Omit adjectives such as "fast" or "light" unless the repo has a measurement |
| `install` | Installation / Instalación | package name, supported versions, extras | Always | Never. Do not offer a package registry unless the repo shows it is published there: explain how to install from the code |
| `example` | Example / Ejemplo | public exports, real signatures; the repo's own examples or tests | Always, with imports and in one block that can be copied | Never; if no use can be traced to code or tests, leave a pending note |
| `terminal` | none | real commands; output only from a real run | It also installs a command, or the example is run from a terminal | The code block already shows it |
| `flow` | How it works / Cómo funciona | the stages the reader's data goes through | There are 3 or more stages that explain the result or where to extend it | It is a set of independent functions |
| `usage` | Common tasks / Tareas comunes | public functions and their options | There are 2 to 5 frequent tasks besides the example | The example covers its use |
| `api` | API / API | public exports with signature and purpose | There are about 8 or fewer | There are more: one line and a link to `docs/api.md` |
| `compatibility` | Compatibility / Compatibilidad | declared versions, platforms, peer dependencies | It declares limits that change whether it can be used | One runtime version, already in `install` |
| `limitations` | Limitations / Limitaciones | limits stated in code, tests or existing docs | At least one would surprise the reader | You only suspect them |
| `development` | Development / Desarrollo | setup, test and build commands | They are declared | There are none |
| `license` | License / Licencia | license file | The file exists | It does not; mention it in the report, it matters most in a library |

## In `docs/`
- `api.md`: with more than about 8 public exports. Group by task, not by file.
- `architecture.md`: only if others extend it with plugins or adapters.
- `configuration.md` and `deployment.md`: omit almost always. A release workflow is a matter for `development`.

## Shape of the example
```markdown
{real import}
{the least preparation the signature requires}
{one call that solves the problem in the intro}
```
Prefer an example from the repo's tests, simplified without changing names or arguments. State the result in a comment only if a test asserts it.

## Common mistakes
- Documenting internal functions: public is what the package exports.
- An example that omits the import or uses a variable that was never defined.
- Assuming that the package name and the import name are the same.
- Promising stability or semantic versioning when the repo does not.
