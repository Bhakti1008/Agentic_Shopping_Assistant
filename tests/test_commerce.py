import pytest

from app import app, cart
from commerce import checkout_quote, manage_cart, search_products


@pytest.fixture(autouse=True)
def reset_cart():
    cart.reset()
    yield
    cart.reset()


def test_search_products_by_price():
    items = search_products(query="electronics", max_price=50)
    assert len(items) == 1
    assert items[0]["sku"] == "SKU-102"


def test_manage_cart_rejects_out_of_stock():
    res = manage_cart(cart, action="add", sku="SKU-301", qty=1)
    assert res["ok"] is False
    assert "Insufficient stock" in res["error"]


def test_manage_cart_rejects_unknown_sku():
    res = manage_cart(cart, action="add", sku="SKU-999", qty=1)
    assert res["ok"] is False


def test_checkout_quote_with_coupon():
    manage_cart(cart, action="add", sku="SKU-102", qty=2)  # 78.00
    quote = checkout_quote(cart, coupon_code="SAVE10")
    assert quote["ok"] is True
    assert quote["subtotal"] == 78.00
    assert quote["discount"] == 7.80
    assert quote["tax"] == 12.64
    assert quote["total"] == 82.84


def test_flask_agent_chat_endpoint():
    client = app.test_client()
    add_resp = client.post("/cart", json={"action": "add", "sku": "SKU-101", "qty": 1})
    assert add_resp.status_code == 200

    chat_resp = client.post("/agent/chat", json={"message": "give me checkout quote SAVE10"})
    assert chat_resp.status_code == 200
    body = chat_resp.get_json()
    assert body["ok"] is True
    assert body["agent"]["tool"] == "checkout_quote"