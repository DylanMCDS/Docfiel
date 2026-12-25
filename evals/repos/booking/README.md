# Booking

Reserva horas en una clínica pequeña: una API guarda los huecos y una web los muestra.

## Instalación

Necesitas Docker, o bien Python 3.12 y pnpm.

```bash
docker compose up --build
```

Sin Docker, arranca la API:

```bash
cd api
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Y en otra terminal, la web:

```bash
cd web
pnpm install
pnpm dev
```

## Componentes

- `api/`: la API, en [api/app/main.py](api/app/main.py).
- `web/`: la interfaz, en `web/src/main.tsx`.

Consulta la [arquitectura](docs/architecture.md), la [API](docs/api.md) y el [despliegue](docs/deployment.md).
