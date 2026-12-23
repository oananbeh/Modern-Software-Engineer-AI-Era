"""Product listing (Chapter 6)."""
import pytest

from inventory.products import list_products


def test_list_products_sorts_by_an_allowed_column(db):
    conn, _ = db
    assert list_products(conn, "price_cents") == ["MUG-01", "TEE-02"]


def test_list_products_rejects_unknown_column(db):
    conn, _ = db
    with pytest.raises(ValueError):
        list_products(conn, "price_cents; DROP TABLE stock")
