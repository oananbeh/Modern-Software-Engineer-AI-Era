"""Acceptance tests for specs/dashboard.md, run in a real browser against a seeded database."""
import re

from conftest import DIST, crit, harness


def stock_rows(page):
    table = page.get_by_role("table").filter(has_text="products")
    return table.locator("tbody tr")


@crit("AC-D1")
def test_stock_table_lists_active_products_with_prices(app):
    page, base, conn = app
    harness.sign_in(page, base)
    rows = stock_rows(page)
    assert rows.count() == conn.execute("SELECT COUNT(*) FROM products WHERE active=1").fetchone()[0]
    mug = rows.filter(has_text="MUG-01")
    assert "$12.00" in mug.inner_text() and "42" in mug.inner_text()


@crit("AC-D2")
def test_low_stock_is_marked_in_text(app):
    page, base, conn = app
    harness.sign_in(page, base)
    low = {r[0] for r in conn.execute(
        "SELECT sku FROM products JOIN stock USING (sku) WHERE available < reorder_point")}
    marked = {r.locator("td").first.inner_text() for r in stock_rows(page).all() if "Low" in r.inner_text()}
    assert marked == low


@crit("AC-D3")
def test_search_filters_by_sku_or_name(app):
    page, base, _ = app
    harness.sign_in(page, base)
    page.get_by_label("Search products").fill("canvas")
    assert {r.locator("td").first.inner_text() for r in stock_rows(page).all()} == {"CAP-03", "BAG-04"}
    page.get_by_label("Search products").fill("pen-0")
    assert stock_rows(page).count() == 1


@crit("AC-D4")
def test_recent_orders_show_totals(app):
    page, base, _ = app
    harness.sign_in(page, base)
    orders = page.get_by_role("table").filter(has_text="Ten most recent")
    assert orders.locator("tbody tr").first.inner_text().startswith("#3")
    assert "$129.60" in orders.inner_text()


@crit("AC-D5")
def test_failed_call_shows_an_error_not_an_empty_table(app):
    page, base, conn = app
    conn.execute("ALTER TABLE orders RENAME TO orders_gone")   # make /api/orders/recent fail
    harness.sign_in(page, base)
    assert page.get_by_role("alert").filter(has_text="Could not load orders").is_visible()
    assert page.get_by_role("table").filter(has_text="Ten most recent").count() == 0


@crit("AC-D6")
def test_no_credentials_in_the_bundle(app):
    _, _, conn = app
    bundle = (DIST / "app.js").read_text()
    tokens = [r[0] for r in conn.execute("SELECT token FROM users")]
    assert not [t for t in tokens if t in bundle]
    assert not re.search(r"Bearer [A-Za-z0-9_-]{8,}", bundle)
