from __future__ import annotations

from dataclasses import dataclass
from typing import Any

CATALOG: dict[str, dict[str, Any]] = {
    "SKU-101": {
        "sku": "SKU-101",
        "name": "Mechanical Keyboard",
        "category": "electronics",
        "price": 79.00,
        "stock": 8,
    },
    "SKU-102": {
        "sku": "SKU-102",
        "name": "Ergonomic Mouse",
        "category": "electronics",
        "price": 39.00,
        "stock": 15,
    },
    "SKU-201": {
        "sku": "SKU-201",
        "name": "Insulated Desk Mug",
        "category": "home",
        "price": 18.50,
        "stock": 3,
    },
    "SKU-301": {
        "sku": "SKU-301",
        "name": "Python Testing Handbook",
        "category": "books",
        "price": 29.00,
        "stock": 0,
    },
}

COUPONS: dict[str, float] = {
    "SAVE10": 0.10,
    "WELCOME5": 0.05,
}

TAX_RATE = 0.18


@dataclass
class CartStore:
    items: dict[str, int]

    def __init__(self) -> None:
        self.items = {}

    def reset(self) -> None:
        self.items.clear()


def search_products(query: str = "", max_price: float | None = None) -> list[dict[str, Any]]:
    q = (query or "").strip().lower()
    results: list[dict[str, Any]] = []

    for item in CATALOG.values():
        matches_query = (
            not q
            or q in item["name"].lower()
            or q in item["category"].lower()
            or q in item["sku"].lower()
        )
        matches_price = max_price is None or item["price"] <= float(max_price)
        if matches_query and matches_price:
            results.append(dict(item))

    return results


def manage_cart(cart: CartStore, action: str, sku: str, qty: int = 1) -> dict[str, Any]:
    action = (action or "").strip().lower()
    sku = (sku or "").strip().upper()

    if action not in {"add", "remove", "set"}:
        return {"ok": False, "error": "Invalid action. Use add, remove, or set."}

    if sku not in CATALOG:
        return {"ok": False, "error": f"Unknown SKU: {sku}"}

    if not isinstance(qty, int) or isinstance(qty, bool):
        return {"ok": False, "error": "Quantity must be an integer."}

    product = CATALOG[sku]

    if action == "remove":
        cart.items.pop(sku, None)
        return {"ok": True, "cart": dict(cart.items)}

    if qty <= 0:
        return {"ok": False, "error": "Quantity must be greater than 0."}

    new_qty = qty if action == "set" else cart.items.get(sku, 0) + qty
    if new_qty > product["stock"]:
        return {
            "ok": False,
            "error": f"Insufficient stock for {sku}. Available: {product['stock']}",
        }

    cart.items[sku] = new_qty
    return {"ok": True, "cart": dict(cart.items)}


def checkout_quote(cart: CartStore, coupon_code: str | None = None) -> dict[str, Any]:
    if not cart.items:
        return {"ok": False, "error": "Cart is empty."}

    line_items: list[dict[str, Any]] = []
    subtotal = 0.0

    for sku, qty in cart.items.items():
        product = CATALOG[sku]
        line_total = round(product["price"] * qty, 2)
        subtotal = round(subtotal + line_total, 2)
        line_items.append(
            {
                "sku": sku,
                "name": product["name"],
                "qty": qty,
                "unit_price": product["price"],
                "line_total": line_total,
            }
        )

    discount_rate = 0.0
    applied_coupon = None
    if coupon_code:
        code = coupon_code.strip().upper()
        if code not in COUPONS:
            return {"ok": False, "error": f"Invalid coupon code: {code}"}
        discount_rate = COUPONS[code]
        applied_coupon = code

    discount = round(subtotal * discount_rate, 2)
    taxable = round(subtotal - discount, 2)
    tax = round(taxable * TAX_RATE, 2)
    total = round(taxable + tax, 2)

    return {
        "ok": True,
        "items": line_items,
        "coupon": applied_coupon,
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "total": total,
    }


def deterministic_agent_reply(message: str, cart: CartStore) -> dict[str, Any]:
    """Rule-based fallback router so the app works offline and in tests."""
    text = (message or "").strip().lower()

    if "checkout" in text or "total" in text or "quote" in text:
        coupon = "SAVE10" if "save10" in text else ("WELCOME5" if "welcome5" in text else None)
        quote = checkout_quote(cart, coupon_code=coupon)
        return {"tool": "checkout_quote", "result": quote}

    if "add" in text and "sku-" in text:
        sku = next((token.upper().rstrip(",.") for token in text.split() if token.startswith("sku-")), "")
        result = manage_cart(cart, action="add", sku=sku, qty=1)
        return {"tool": "manage_cart", "result": result}

    query = ""
    for term in ("keyboard", "mouse", "mug", "book", "electronics", "home"):
        if term in text:
            query = term
            break

    items = search_products(query=query)
    return {"tool": "search_products", "result": items}