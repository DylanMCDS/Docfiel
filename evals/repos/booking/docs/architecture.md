# Arquitectura

```mermaid
flowchart LR
  web --> api --> db
```

La web lee la dirección de la API en `VITE_API_URL`. La API guarda los huecos en la base de datos de `DATABASE_URL` y envía correos desde `api/app/mail.py`.

Las tablas se crean con [001_slots.sql](../api/migrations/001_slots.sql).
