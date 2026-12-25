# Despliegue

## Variables

| Variable | Uso |
|---|---|
| `DATABASE_URL` | Base de datos |
| `MAIL_SENDER` | Remitente de los correos |

## Imágenes

```bash
docker build -t booking-api ./api
docker compose build web
docker compose logs api
```

Para la web sola:

```bash
pnpm --dir web build
```

El [Dockerfile](../api/Dockerfile) instala `api/requirements.txt`. Más contexto en la [arquitectura](architecture.md).
