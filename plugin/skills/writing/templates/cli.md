# Template: CLI

The reader wants to install it and see one useful result. Show the most common command before the full list.

## README sections, in order

| ID | Heading (en / es) | Facts it needs | Include | Omit |
|---|---|---|---|---|
| `cover` | none | name, purpose, visual identity | Always | Never |
| `intro` | none | the task it solves, input and output, up to 3 badges | Always: one sentence that says what goes in and what comes out | Omit the comparison with doing it by hand unless the repo explains it |
| `terminal` | none | real commands; output only from a real run | There is at least one runnable command. Without real output, show only the commands | It needs credentials or data to show anything meaningful |
| `install` | Installation / Instalación | package name, entry point, runtime and version | Always | Never. Do not offer a package registry unless the repo shows it is published there: explain how to install from the code |
| `safety` | Before you run it / Antes de ejecutarlo | what it deletes, overwrites or sends; dry-run option | It changes files, data or remote services. | It only reads |
| `quick-start` | Quick start / Primeros pasos | the most common command and its required arguments | Always, with a single case from start to finish | Merge into `usage` if there is only one command |
| `usage` | Usage / Uso | commands, arguments, options, defaults | There are 2 or more commands or options; a table with purpose and example | More than about 12 commands: keep the main ones and point to the help option, if it exists |
| `flow` | How it works / Cómo funciona | the stages from input to output | The input goes through 3 or more stages the reader should know | It does one thing, or `terminal` already shows it |
| `configuration` | Configuration / Configuración | config file, environment variable names, precedence in code | It reads a file or variables | It takes everything as arguments |
| `exit-codes` | Exit codes / Códigos de salida | codes defined in code | It defines codes besides 0 and 1, or is meant for CI | It only uses success and failure |
| `development` | Development / Desarrollo | setup and test commands | They are declared and differ from installing it as a user | There are none |
| `license` | License / Licencia | license file | The file exists | It does not; mention it in the report |

## In `docs/`
- `configuration.md`: if the config file has its own format with several options.
- `architecture.md`: only if it has plugins or stages that others extend. Omit it in most CLIs.
- `api.md`: omit, unless it is also imported as a library.

## Shape of a command entry
```markdown
| `{command} {arguments}` | {what it does, starting with a verb} | {real example} |
```
Copy names, options and defaults from the code that defines them, not from an old help text.

## Common mistakes
- Pasting invented output in the terminal block.
- Mixing the command for users with the one for developing it.
- Mentioning that it overwrites or deletes only after the example that does it.
- Documenting an option that is declared but that the code never reads.
