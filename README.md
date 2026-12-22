# Agentic Shopping Assistant

A small Flask + Python commerce backend with deterministic tool functions (`search_products`, `manage_cart`, `checkout_quote`), input/stock validation, an optional Gemini routing hook, and `pytest` unit tests.

## Run Locally
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
python app.py