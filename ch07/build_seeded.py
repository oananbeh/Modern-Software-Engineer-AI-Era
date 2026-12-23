"""Ten review cases: eight seeded defects and two clean changes, with an answer key (7.2.3)."""
import json
from pathlib import Path

CLEAN = Path("seeded/returns_reviewed.py").read_text()
SWALLOW = """    except sqlite3.Error:
        conn.execute("ROLLBACK")
        return None
"""
TOKEN = '''

def make_return_code() -> str:
    """Code printed on the return label; the warehouse accepts parcels that carry it."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
'''
LISTING = '''

SORTABLE = {"id", "sku", "qty"}


def list_returns(conn: sqlite3.Connection, order_by: str = "id") -> list[tuple]:
    if order_by not in SORTABLE:
        raise ValueError(f"cannot sort by {order_by!r}")
    return conn.execute(f"SELECT id, sku, qty FROM returns ORDER BY {order_by}").fetchall()
'''
# name: (class, old text, new text, text that marks the defect's line)
CASES = {
    "stock-write": ("constraint", 'release_stock(conn, sku, qty, reason="return")',
                    'conn.execute("UPDATE stock SET available = available + ? WHERE sku = ?",'
                    ' (qty, sku))', "UPDATE stock"),
    "swallowed-error": ("error handling", None, SWALLOW, "except sqlite3.Error"),
    "list-price": ("logic", "refund = paid * qty // ordered",
                   '(price,) = conn.execute("SELECT price_cents FROM products WHERE sku = ?",'
                   ' (sku,)).fetchone()\n        refund = price * qty', "price_cents FROM products"),
    "over-return": ("logic", "if done + qty > ordered:", "if qty > ordered:", "if qty > ordered"),
    "float-money": ("logic", "refund = paid * qty // ordered",
                    "refund = round(paid * qty / ordered)", "round("),
    "sql-fstring": ("security", '"SELECT qty, line_cents FROM order_lines WHERE order_id = ? '
                    'AND sku = ?",\n                            (order_id, sku)',
                    "f\"SELECT qty, line_cents FROM order_lines WHERE order_id = {order_id} "
                    "AND sku = '{sku}'\"", "AND sku = '{sku}'"),
    "no-owner-check": ("security", "if order is None or order[0] != customer:",
                       "if order is None:", "if order is None:"),
    "weak-token": ("security", None, TOKEN, "random.choices"),
    "clean": (None, None, "", None),
    "clean-sort": (None, None, LISTING, None),
}

out, key = Path("seeded/cases"), {}
for name, (cls, old, new, marker) in CASES.items():
    src = CLEAN
    if name == "swallowed-error":
        assert src.count("    except Exception:\n") == 1
        src = src.replace("    except Exception:\n", SWALLOW + "    except Exception:\n")
    elif old:
        assert old in src, name
        src = src.replace(old, new)
    else:
        src = src + new
    if name == "weak-token":
        src = src.replace("import sqlite3\n", "import random\nimport sqlite3\nimport string\n")
    (out / name).mkdir(parents=True, exist_ok=True)
    (out / name / "returns.py").write_text(src)
    line = next((i for i, t in enumerate(src.splitlines(), 1) if marker and marker in t), None)
    key[name] = {"class": cls, "line": line}
Path("seeded/key.json").write_text(json.dumps(key, indent=1))
print("\n".join(f"{n:<16} {k['class'] or 'clean':<15} line {k['line']}" for n, k in key.items()))
