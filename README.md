# HomeMadeCandle — online candle shop

A Flask web application with a public storefront and an admin panel. It is a learning project: there is no online payment.

**Live demo:** https://homemadecandle.onrender.com (free hosting, the first request may take about a minute)

## Features

- Product catalog with photo slider, color options and ready-made compositions
- Session-based cart without page reloads
- Checkout that starts with the contact method: phone, Viber or Telegram
- Phone verification through a Telegram bot, order summary before confirmation
- Nova Poshta pickup point selection (demo data) or self-pickup
- Telegram notification about every new order
- Admin panel: products, photos, colors, color palette and compositions
- Order management: status filter, manual phone confirmation, new order counter
- Login is locked for 15 minutes after 5 failed attempts
- CSRF protection, server-side validation, custom error pages, logging

## Tech stack

Python 3.12+, Flask 3, SQLAlchemy 2, Alembic, PostgreSQL, Supabase Storage, Pillow, Bootstrap 5, pytest, Gunicorn, Render.

## Project structure

```
app.py               application factory and CLI commands
blueprints/          public, shop and admin routes
services/            business logic: cart, orders, images, phone verification, Telegram, Nova Poshta
models.py            database models
migrations/          Alembic migrations
templates/, static/  frontend
tests/               automated tests
```

## Local setup

```bash
git clone https://github.com/Vitalii-48/HomeMadeCandle.git
cd HomeMadeCandle
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then fill in the values
flask --app app db upgrade
flask --app app create-admin
flask --app app run --debug
```

The site runs at http://127.0.0.1:5000, the admin panel at `/admin`.

## Phone verification

| Mode | How it works |
|---|---|
| Local | `flask --app app telegram-bot` (polling) in a second terminal |
| Production | webhook: `flask --app app set-webhook https://your-site` |
| Demo code | phone or Viber: enter the code shown on the page. No SMS is sent, so the order stays unverified until the admin confirms it |

Use separate bots for local development and production: one bot cannot use polling and a webhook at the same time.

## Deploy (Render)

- Build command: `pip install -r requirements.txt && flask --app app db upgrade`
- Start command: `gunicorn --bind 0.0.0.0:$PORT "app:create_app()"`
- Environment variables: see `.env.example`

## Tests

```bash
python -m pytest
```

## AI assistance

Built with the help of AI tools (Claude) for code review, refactoring and testing.