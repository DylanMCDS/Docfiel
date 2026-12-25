# Tono: español

Escribe como quien le explica el proyecto a un colega en su mesa: directo, concreto y sin vender.

## Reglas
- Trata de **tú**, con imperativo en los pasos: "Instala las dependencias". No mezcles tú, usted y vos, ni "instalar" con "instala" en una misma lista.
- Español neutro: evita regionalismos y usa palabras que se entiendan en cualquier país.
- Presente y voz activa: "El worker envía el correo", no "El correo será enviado". Usa poco la pasiva con "se".
- Una idea por frase, unas 25 palabras como máximo. Lo importante va primero.
- Mayúscula solo en la primera palabra de los títulos: "Primeros pasos", no "Primeros Pasos". Sin dos puntos al final ni emojis.
- Signos completos: abre `¿` y `¡`, y escribe las tildes también en los títulos.
- Nombra las cosas como en el código y entre comillas invertidas: archivos, comandos, variables, opciones. No los traduzcas.
- Traduce lo que tenga una palabra común: "despliegue", "pruebas", "rama", "contraseña". Deja en inglés lo que se usa así: "endpoint", "commit", "script", "worker". Elige una forma y mantenla.
- Explica una sigla o un término del dominio la primera vez, salvo que todo lector de ese tipo de proyecto lo conozca.
- Cifras y nombres en lugar de adjetivos. Si no hay ninguno, quita el adjetivo.
- El enlace dice adónde lleva: "consulta la guía de configuración", nunca "haz clic aquí".

## Lo que se borra al verlo

| Frase | Qué hacer |
|---|---|
| "potente", "robusto", "innovador", "de vanguardia", "moderno", "intuitivo" | Di qué hace o da la medida |
| "simplemente", "solo tienes que", "fácilmente", "obviamente" | Bórralo: si a la persona le falla, la ofende |
| "Este proyecto es un…", "Bienvenido a…" | Empieza por lo que hace |
| "permite la realización de", "llevar a cabo la instalación" | Usa el verbo: "hace", "instala" |
| "a nivel de", "en el marco de", "cabe destacar que", "es importante mencionar" | Bórralo y di lo que sigue |
| "No es solo X, es Y" | Afirma Y |
| "solución integral", "llevar al siguiente nivel", "en el mundo actual" | Borra la frase |
| "etc.", "y mucho más" | Termina la lista o di qué tipo de cosas abarca |

Calcos del inglés: "soporta" → "admite"; "remover" → "quitar"; "correr un comando" → "ejecutar"; "librería" es aceptable por uso, "aplicar a" con el sentido de solicitar no lo es.

## Antes y después
Los proyectos de estos ejemplos son ficticios.

| Antes | Después |
|---|---|
| Una solución potente y moderna para la gestión integral de reservas. | Una clínica pequeña recibe reservas en línea y ve el día de cada médico en una sola pantalla. |
| ¡Simplemente configura las variables de entorno y listo! | Copia `.env.example` como `.env` y define `DATABASE_URL`. Sin ella, el servidor no arranca. |
| Se realiza un manejo robusto de los errores. | Si una importación falla, los datos anteriores quedan intactos y aparece la lista de filas rechazadas. |

## Revisión final
- [ ] ¿Cada frase le dice al lector algo que necesita? Si al borrarla no se pierde nada, bórrala.
- [ ] ¿La introducción serviría para otro proyecto? Entonces le falta ser concreta.
- [ ] ¿Hay alguna afirmación de calidad sin prueba?
- [ ] ¿Suena a español escrito por una persona, o a una traducción?
