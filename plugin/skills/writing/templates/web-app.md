# Template: web app

The reader wants to see what it looks like, then run it locally. Lead with what a person can do in it, not with the stack.

## README sections, in order

| ID | Heading (en / es) | Facts it needs | Include | Omit |
|---|---|---|---|---|
| `cover` | none | name, purpose, visual identity | Always | Never |
| `intro` | none | purpose, audience, up to 3 badges | Always: one sentence with what it does and for whom, then at most two more | Omit the audience if the repo does not show it |
| `screenshots` | Screenshots / Capturas | image files of the interface | The repo has current images | The images show screens that no longer exist. With no images, leave a pending note |
| `features` | What you can do / Qué puedes hacer | routes, screens, main actions | There are 3 or more distinct actions; 3 to 6 bullets, each one a user action | The intro already says it all |
| `flow` | How it works / Cómo funciona | the path from action to result | One clear path of 3 or more steps | It is only listing and editing records |
| `install` | Installation / Instalación | runtime and version, package manager, dependencies, setup scripts | Always | Never; what is unknown gets a pending note |
| `configuration` | Configuration / Configuración | environment variable names, where they are read, declared defaults | The code reads at least one variable | It reads none, or `docs/configuration.md` exists: leave one line and the link inside `install` |
| `run` | Run it locally / Ejecutar en local | start script, declared port | There is a start command | Merge into `install` if it is a single command |
| `scripts` | Commands / Comandos | declared scripts | There are 3 or more useful ones besides start: test, build, lint | They are internal hooks or aliases |
| `structure` | Project structure / Estructura del proyecto | top folders and their role | A newcomer could not guess where to edit; 8 lines at most | The framework's standard layout, unchanged |
| `deployment` | Deployment / Despliegue | platform files, workflow | The repo has deployment files | It has none. Do not suggest a platform |
| `license` | License / Licencia | license file | The file exists | It does not; mention it in the report |

## In `docs/`
- `architecture.md`: if it has its own backend, jobs or outside services. Omit it for a static site.
- `api.md`: only if other programs are meant to call its endpoints. Omit it when they only serve its own interface.
- `configuration.md` and `deployment.md`: by the general rule.

## Shape of the opening
```markdown
{cover}

{Name} lets {who} {do what} {in what situation}.
{What makes it different, only if the code shows it.}
```

## Common mistakes
- Opening with the list of technologies. They belong in `install`, or in one line at the end of the intro.
- Giving the framework's usual port without finding it in the repo. If it is not declared, say that the terminal prints the address, and only when the start command does so.
- Forgetting the database or service without which the first screen fails.
- Publishing demo credentials found in the code.
