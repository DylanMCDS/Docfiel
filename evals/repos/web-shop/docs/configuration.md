# Configuration

Copy `.env.example` to `.env` in the root and fill it in.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Connection to the database |
| `STRIPE_SECRET_KEY` | Creates payment sessions |
| `NEXT_PUBLIC_SITE_URL` | Address that Stripe returns to |

The connection is read in [lib/catalog.ts](../lib/catalog.ts).
