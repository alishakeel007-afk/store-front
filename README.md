# The Storefront

A minimalist Flask + SQLite ecommerce demo that follows the PRD in [`ecommerce_store_project.md`](./ecommerce_store_project.md).

## Features

- Public storefront at `/` for browsing products and placing orders
- Hidden manager login at `/manager_login`
- Protected manager panel at `/manager_panel`
- Product create, edit, and delete flows
- Order review and order-status updates
- SQLite database with starter products

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

The app is configured to bind to port `80` to match the PRD. On Windows, you may need to run the terminal as Administrator. If port `80` is unavailable during development, change the port in [`app.py`](./app.py).
