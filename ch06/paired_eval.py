"""Score vulnerability detectors on vulnerable/fixed pairs (PrimeVul-style pairwise metrics).

A detector maps a function's source to True (vulnerable) or False. On each pair:
  correct  - flags the vulnerable version only     both-vuln - flags both
  both-ok  - flags neither                         reversed  - flags the fixed version only
"""
import inspect
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "stockroom-ch06"))   # sh ../checkpoint.sh ch06
from inventory import products, stock  # noqa: E402

NO_ALLOWLIST = '''def list_products(conn, order_by="sku"):
    sql = f"SELECT sku FROM products WHERE active = 1 ORDER BY {order_by}"
    return [r[0] for r in conn.execute(sql)]
'''
PAIRS = {
    "search_products (injection)": (inspect.getsource(products.search_products),
                                    inspect.getsource(products.search_products_safe)),
    "reserve_stock (race)": (inspect.getsource(stock.reserve_stock),
                             inspect.getsource(stock.reserve_stock_atomic)),
    "list_products (injection)": (NO_ALLOWLIST, inspect.getsource(products.list_products)),
}


def ruff_s(source: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(source)
    done = subprocess.run(["ruff", "check", "--select", "S", "--no-cache", "--quiet", f.name],
                          capture_output=True, text=True, check=False)
    Path(f.name).unlink()
    return done.returncode != 0


def keyword(source: str) -> bool:
    return "execute(" in source and 'f"' in source


def score(name: str, detect) -> None:
    counts = {"correct": 0, "both-vuln": 0, "both-ok": 0, "reversed": 0}
    rows = []
    for pair, (vuln, fixed) in PAIRS.items():
        v, f = detect(vuln), detect(fixed)
        kind = {(True, False): "correct", (True, True): "both-vuln",
                (False, False): "both-ok", (False, True): "reversed"}[(v, f)]
        counts[kind] += 1
        rows.append(f"    {pair:<30} {kind}")
    print(f"{name}: " + ", ".join(f"{k} {c}" for k, c in counts.items()))
    print("\n".join(rows))


if __name__ == "__main__":
    score("ruff --select S", ruff_s)
    score("keyword (execute + f-string)", keyword)
