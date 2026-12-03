# Blue Trestle

Blue Trestle is a Django storefront prototype for defensive cybersecurity, authorized security labs, and ESP32/electronics bench work. The sample catalog includes FIDO2 security keys, cable diagnostics, ESP32 boards, and soldering/bench gear. The app includes category/search/sort browsing, product details, a session-based shopping bag, step-by-step project guides, unpaid demo checkout, an optional Stripe test-mode checkout path, order records, and Django admin.

This is a prototype, not a production-ready ecommerce service. Product details, prices, stock, and suppliers must be verified before sale. Shipping, tax, fulfillment, and refunds are not implemented. See the [product roadmap](ROADMAP.md) for staged launch work and readiness gates.

## Contents

- [Project structure](#project-structure)
- [Requirements and local setup](#requirements-and-local-setup)
- [Development commands](#development-commands)
- [Application behavior](#application-behavior)
- [Data model](#data-model)
- [Stripe test checkout](#stripe-test-checkout)
- [Configuration reference](#configuration-reference)
- [Tests](#tests)
- [Security and scope](#security-and-scope)
- [Current limitations](#current-limitations)

## Project structure

```text
config/                         Django project settings and root URLs
marketplace/                    Catalog, cart, order, tutorial, and payment app
  management/commands/          Catalog seeding and Stripe reservation reconciliation
  migrations/                   Database schema history
  templatetags/                 Local/remote product-image URL helper
static/marketplace/              Storefront CSS, JavaScript, and product images
templates/marketplace/           Catalog, product, cart, checkout, and project pages
README.md                        Developer and operator guide
ROADMAP.md                       Product roadmap and launch gates
```

`config/urls.py` mounts the Django admin at `/admin/` and the storefront at `/`. Named storefront routes are in `marketplace/urls.py`.

## Requirements and local setup

- Python 3.12 or newer (the project is currently exercised with Python 3.14).
- pip and a virtual environment.
- Stripe CLI only if you want to test webhook delivery locally.

From the project directory:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
export DJANGO_DEBUG=1
export DJANGO_SECRET_KEY='replace-with-a-long-random-local-development-value'
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_marketplace
.venv/bin/python manage.py runserver
```

Open <http://127.0.0.1:8000/>. Create a local admin account with:

```bash
.venv/bin/python manage.py createsuperuser
```

The local database is SQLite at `db.sqlite3`. Production mode rejects SQLite; configure `DJANGO_DATABASE_ENGINE` and the matching `DJANGO_DATABASE_*` environment values for a supported row-locking database. Static images are stored in `static/marketplace/images/`; their credits and licenses are listed in [`static/marketplace/images/ATTRIBUTION.md`](static/marketplace/images/ATTRIBUTION.md). Google Fonts are requested from Google Fonts; storefront product images are served locally.

### Seed data

`seed_marketplace` creates missing sample products and tutorials. It does not generally overwrite existing catalog details or inventory, so update products through Django admin or a deliberate data migration when changing operator-managed records. It also repairs image paths for a small, known set of legacy demo products and labels representative solder-wire imagery.

In development only, `--reset-demo` deletes retired demo products that have no order items. It is rejected when `DEBUG` is false:

```bash
.venv/bin/python manage.py seed_marketplace --reset-demo
```

Review the command and database before using the reset option; it intentionally does not delete products referenced by orders.

## Development commands

Run the app checks and test suite:

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py test marketplace
.venv/bin/python manage.py makemigrations --check --dry-run
```

Apply committed migrations to the local database:

```bash
.venv/bin/python manage.py migrate
```

To reconcile expired Stripe test sessions and release stale stock reservations:

```bash
.venv/bin/python manage.py reconcile_stripe_reservations
```

This command requires valid Stripe test-mode keys and network access to Stripe. Schedule it periodically in a deployed test environment; Stripe webhooks are still the primary payment lifecycle signal.

## Application behavior

### Catalog and projects

- The home page lists in-stock products and supports category, product/maker text search, and sorting (`featured`, `price_asc`, `price_desc`, `newest`).
- Categories with no in-stock products are hidden. Product detail pages show stock, product information, and add-to-bag controls.
- Project list/detail pages show step-by-step guides, safety notes, and related catalog products.
- Project tutorials and catalog products can be managed in Django admin.
- The hero carousel is client-side, with keyboard/manual controls and reduced-motion handling.

### Shopping bag and orders

- The shopping bag is stored in the visitor's Django session. Quantities are limited to available stock.
- Checkout rechecks stock inside a database transaction and creates an order snapshot with item names, unit prices, and quantities.
- **Unpaid demo mode:** when both Stripe environment variables are unset, checkout records an order marked `Demo (not paid)`, reduces stock, and clears the bag. No charge is collected. Demo orders are not fulfilled; reset demo inventory manually before another demo if appropriate.
- **Stripe test mode:** checkout reserves stock and keeps the bag until verified payment. A signed webhook or verified Checkout Session return marks the order paid. Cancelled or expired sessions release stock. The 35-minute reservation reconciler covers cases where a webhook is missed.

### Main routes

| Route | Purpose |
|---|---|
| `/` | Searchable, filterable, sortable catalog |
| `/products/<slug>/` | Product detail |
| `/projects/` | Project/tutorial index |
| `/projects/<slug>/` | Tutorial detail |
| `/cart/` | Session shopping bag |
| `/checkout/` | Demo or Stripe test checkout |
| `/checkout/cancel/<uuid>/` | Cancelled Stripe session return |
| `/orders/<uuid>/` | Order confirmation/status |
| `/webhooks/stripe/` | Signed Stripe webhook endpoint |
| `/admin/` | Django administration |

## Data model

- **Product:** catalog identity, category, maker, price, image path/alt text, stock, and featured state.
- **Order:** customer/contact and delivery address, total, order/payment status, Stripe session reference, and reservation bookkeeping.
- **OrderItem:** immutable-at-purchase product name, unit price, and quantity associated with an order.
- **StripeWebhookEvent:** unique Stripe event ID for webhook retry/idempotency handling.
- **ProjectTutorial:** difficulty, duration, introduction, JSON step list, safety note, image, and related products.

The catalog and tutorial content are currently stored in the database; project steps are structured JSON edited through Django admin. Orders do not yet have a complete shipping, fulfillment, or refund lifecycle.

## Stripe test checkout

With both keys unset, checkout stays in unpaid demo mode. To exercise payment flow, configure a Stripe test secret and webhook signing secret before starting Django:

```bash
export STRIPE_SECRET_KEY=sk_test_your_test_secret_key
export STRIPE_WEBHOOK_SECRET=whsec_your_test_webhook_secret
```

Only a Stripe test secret (`sk_test_...`) and webhook secret (`whsec_...`) are accepted. If only one value is configured or a value has an unsupported prefix, checkout is disabled rather than falling back to demo mode. The app currently supports USD checkout only.

For local webhook testing, run the Stripe CLI in another terminal:

```bash
stripe listen --forward-to http://127.0.0.1:8000/webhooks/stripe/
```

Set `STRIPE_WEBHOOK_SECRET` to the `whsec_...` secret printed by the CLI, restart Django, then use Stripe test cards and events. Do not expose or commit credentials. Webhook signatures are verified before event processing; repeated event IDs are ignored.

Stripe test checkout is not approval for live sales. Live payment keys are intentionally rejected. Production payments require the operational, tax, legal, fulfillment, support, and security work listed in [`ROADMAP.md`](ROADMAP.md).

## Configuration reference

Settings are read in `config/settings.py`:

| Variable | Default | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | Insecure local development key | Django signing/session secret. Set a strong secret outside local development. |
| `DJANGO_DEBUG` | `1` | Django debug mode; must be disabled outside development. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated allowed hostnames. |
| `STRIPE_SECRET_KEY` | Empty | Stripe test-mode API secret (`sk_test_...`). |
| `STRIPE_WEBHOOK_SECRET` | Empty | Stripe webhook signing secret (`whsec_...`). |
| `STRIPE_CURRENCY` | `usd` | Checkout currency; currently only `usd` is supported. |

The project currently uses SQLite and local static-file serving for development. It does not include production settings, a production database adapter, an asset build pipeline, or deployment manifests.

## Tests

The marketplace tests cover catalog search/filter/sort and category counts, image URL rendering, project/admin behavior, seed safety, cart/checkout behavior, Stripe test-key gating, stock reservation/release, webhook signature and idempotency, amount verification, and reservation reconciliation.

Run them with:

```bash
.venv/bin/python manage.py test marketplace
```

## Security and scope

Blue Trestle is for defensive security products, account protection, owned-device troubleshooting, and authorized lab work. Product descriptions and tutorials should not encourage unauthorized access. The ESP32 microdrone project is a guarded, manually piloted build where the ESP32 only logs read-only telemetry; it does not control, navigate, or stabilize the aircraft.

Do not use the project as-is to accept live payments or hold real customer data. Before any real launch, complete the roadmap's supplier verification, shipping/tax/refund policies, production secret handling, HTTPS/security configuration, monitoring, backups/restore tests, and operational procedures.
