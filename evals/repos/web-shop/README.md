<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/cover-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/images/cover-light.svg">
  <img src="docs/images/cover-light.svg" alt="Web shop: a parcel slides along a shelf into its gap" width="100%">
</picture>

# Web shop

Sells a small catalog and takes payments with Stripe.

## Installation

You need Node.js 20 or later and Docker.

```bash
git clone https://github.com/example/web-shop.git
cd web-shop
npm ci
cp .env.example .env
```

Set `DATABASE_URL` and `STRIPE_SECRET_KEY` in `.env`. The [configuration guide](docs/configuration.md) lists every variable.

```bash
docker compose up -d db
npm run db:seed
npm run dev
```

## Structure

| Path | What it holds |
|---|---|
| `app/` | Pages and the checkout endpoint |
| `lib/payments.ts` | Creates the payment session |
| `scripts/seed.mjs` | Fills the catalog |

## Tests

Run `npm test`. To publish the site, follow the [deployment steps](docs/deployment.md#build).
