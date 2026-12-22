from __future__ import annotations

import os
from flask import Flask, jsonify, request

from commerce import (
    CartStore,
    checkout_quote,
    deterministic_agent_reply,
    manage_cart,
    search_products,
)

app = Flask(__name__)
cart = CartStore()

@app.get("/")
def home():
    return jsonify({
        "app": "Agentic Shopping Assistant",
        "endpoints": {
            "GET /health": "Server health check",
            "GET /products?q=&max_price=": "Search products",
            "POST /cart": "Add, remove, or set cart items",
            "POST /checkout/quote": "Calculate checkout quote",
            "POST /agent/chat": "Chat with the shopping assistant",
        },
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/products")
def products():
    query = request.args.get("q", "")
    max_price_raw = request.args.get("max_price")
    max_price = float(max_price_raw) if max_price_raw is not None else None
    return jsonify({"products": search_products(query=query, max_price=max_price)})


@app.post("/cart")
def update_cart():
    payload = request.get_json(silent=True) or {}
    result = manage_cart(
        cart=cart,
        action=payload.get("action", ""),
        sku=payload.get("sku", ""),
        qty=payload.get("qty", 1),
    )
    status_code = 200 if result.get("ok") else 400
    return jsonify(result), status_code


@app.post("/checkout/quote")
def quote():
    payload = request.get_json(silent=True) or {}
    result = checkout_quote(cart=cart, coupon_code=payload.get("coupon_code"))
    status_code = 200 if result.get("ok") else 400
    return jsonify(result), status_code


@app.post("/agent/chat")
def agent_chat():
    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"ok": False, "error": "message is required"}), 400

    # Optional Gemini hook: only runs if GEMINI_API_KEY is set; falls back cleanly.
    if os.getenv("GEMINI_API_KEY"):
        try:
            from google import genai

            client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=(
                    "Classify the user's shopping intent into one of "
                    "search_products, manage_cart, or checkout_quote in 1 line: "
                    f"{message}"
                ),
            )
            llm_hint = (response.text or "").strip()
            fallback = deterministic_agent_reply(message, cart)
            fallback["llm_hint"] = llm_hint
            return jsonify({"ok": True, "agent": fallback})
        except Exception as exc:
            fallback = deterministic_agent_reply(message, cart)
            fallback["fallback_reason"] = str(exc)
            return jsonify({"ok": True, "agent": fallback})

    return jsonify({"ok": True, "agent": deterministic_agent_reply(message, cart)})


if __name__ == "__main__":
    app.run(debug=True, port=5000)