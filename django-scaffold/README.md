# Blue Trestle

Blue Trestle is a Django storefront prototype for defensive cybersecurity and authorized security labs. The sample catalog includes FIDO2 security keys, network diagnostics, ESP32 boards, and soldering/bench gear. It has category and text search, sorting, a session-based bag, guided projects, checkout, order records, and Django admin.

See the [product roadmap](ROADMAP.md) for prioritized launch phases, readiness gates, and the decision criteria for expanding into a multi-vendor marketplace.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_marketplace
.venv/bin/python manage.py runserver
```

Open http://127.0.0.1:8000. Product photos are served from `static/marketplace/images/`; attribution and license notes are in `static/marketplace/images/ATTRIBUTION.md`. Google Fonts are loaded externally.

## Checkout modes

With Stripe keys unset, checkout records a clearly labeled **unpaid demo order**. No charge is collected. To exercise payment flow, configure Stripe test credentials before starting Django:

```bash
export STRIPE_SECRET_KEY=sk_test_your_test_secret_key
export STRIPE_WEBHOOK_SECRET=whsec_your_test_webhook_secret
```

The application rejects live-mode secret keys. When both values are unset, checkout stays in unpaid demo mode; if only one is set or either has an unsupported key prefix, checkout is disabled. For local webhook testing, use the Stripe CLI to forward events to `http://127.0.0.1:8000/webhooks/stripe/` and set `STRIPE_WEBHOOK_SECRET` to the signing secret it provides. Stripe payment is confirmed only from a valid signed webhook or a verified Checkout Session return. Reservations expire after 35 minutes; schedule `.venv/bin/python manage.py reconcile_stripe_reservations` periodically to expire stale Stripe sessions and release stock if a webhook is missed.

Shipping, taxes, fulfillment, and refunds are not implemented. Do not use this prototype to accept live payments or represent sample product prices, stock, or supplier details as verified. Product testing is intended only for devices and networks you own or are explicitly authorized to assess. For admin access, create a local account with `.venv/bin/python manage.py createsuperuser`.