# Blue Trestle

A small Django marketplace demo for defensive cybersecurity and authorized security labs. The sample catalog focuses on FIDO2 security keys, privacy accessories, network diagnostics, ESP32 lab boards, and soldering/ESD bench gear. It includes a browsable catalog, category and text search, a session-based shopping bag, checkout, order records, and Django admin.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_marketplace
.venv/bin/python manage.py runserver
```

Open http://127.0.0.1:8000. Product photography and typefaces load from Unsplash and Google Fonts. Orders are recorded and inventory is reserved, but this demo does not collect payment or arrange shipping. Product testing is intended only for systems you own or are explicitly authorized to assess. For admin access, create a local account with `.venv/bin/python manage.py createsuperuser`.