"""Check the seams between page, API, and database for the purchase-order feature.

I1 contract   GET /api/purchase-orders matches contracts/purchase_orders.schema.json
I2 authz      the approve route refuses anonymous (401) and staff (403) callers
I3 schema     approving as a manager works on a database built only from migrations/
I4 conflict   approving the same order twice is refused (409)
I5 page       every field the panel reads is in the contract; formatCents gets only *_cents
"""
import json
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import harness
from api.routes import ROUTES

CONTRACT = json.loads((harness.ROOT / "contracts/purchase_orders.schema.json").read_text())
TYPES = {"integer": int, "string": str, "null": type(None)}


def call(base, method, path, token=None):
    req = urllib.request.Request(base + path, method=method, data=b"{}" if method == "POST" else None,
                                 headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def violations(rows) -> list[str]:
    item, out = CONTRACT["items"], set()
    for row in rows:
        out |= {f"missing {k}" for k in item["required"] if k not in row}
        out |= {f"extra {k}" for k in row if k not in item["properties"]}
        for k, v in row.items():
            spec = item["properties"].get(k, {})
            allowed = spec.get("type", [])
            allowed = [allowed] if isinstance(allowed, str) else allowed
            if allowed and not any(type(v) is TYPES[t] for t in allowed):
                out.add(f"{k} is {type(v).__name__}")
    return sorted(out)


def page_fields(panel: Path) -> list[str]:
    src, props = panel.read_text(), CONTRACT["items"]["properties"]
    out = [f"reads p.{f}, not in contract" for f in sorted(set(re.findall(r"\bp\.(\w+)", src)))
           if f not in props]
    out += [f"formatCents(p.{f}): not a *_cents field" for f in re.findall(r"formatCents\(p\.(\w+)\)", src)
            if not f.endswith("_cents")]
    return out


def checks(routes, migrations, panel, patch=None) -> list[tuple[str, bool, str]]:
    results = []
    with harness.running(routes=routes, conn=harness.database(migrations, patch)) as (base, _):
        status, rows = call(base, "GET", "/api/purchase-orders", harness.STAFF)
        bad = violations(rows) if status == 200 else [f"HTTP {status}"]
        results.append(("I1 contract", not bad, "; ".join(bad) or "matches"))
        anon = call(base, "POST", "/api/purchase-orders/1/approve")[0]
        staff = call(base, "POST", "/api/purchase-orders/2/approve", harness.STAFF)[0]
        results.append(("I2 authz", (anon, staff) == (401, 403), f"anonymous {anon}, staff {staff}"))
    with harness.running(routes=routes, conn=harness.database(migrations, patch)) as (base, _):
        first = call(base, "POST", "/api/purchase-orders/1/approve", harness.MANAGER)
        results.append(("I3 schema", first[0] == 200, f"manager {first[0]} {first[1].get('error', '')}"))
        again = call(base, "POST", "/api/purchase-orders/1/approve", harness.MANAGER)[0]
        results.append(("I4 conflict", again == 409, f"second approval {again}"))
    bad = page_fields(panel)
    results.append(("I5 page", not bad, "; ".join(bad) or "fields match"))
    return results


def run(name, routes, migrations, panel, patch=None) -> bool:
    print(f"== {name}")
    results = checks(routes, migrations, panel, patch)
    for check, ok, detail in results:
        print(f"  {'ok  ' if ok else 'FAIL'} {check:12} {detail[:78]}")
    return all(ok for _, ok, _ in results)


if __name__ == "__main__":
    gen = Path(__file__).resolve().parent / "generated_po"
    sys.path.insert(0, str(gen))
    from routes_po import PO_ROUTES
    from dev_db import patch
    gen_routes = [r for r in ROUTES if "purchase-orders" not in r.pattern] + PO_ROUTES
    no003 = Path(tempfile.mkdtemp())
    for f in (harness.ROOT / "migrations").glob("00[12]_*.sql"):
        shutil.copy(f, no003)
    panel = harness.ROOT / "dashboard/src/panels/PurchaseOrdersPanel.tsx"
    run("generated, developer's database", gen_routes, no003, gen / "PurchaseOrdersPanel.tsx", patch)
    run("generated, database from migrations", gen_routes, no003, gen / "PurchaseOrdersPanel.tsx")
    ok = run("reviewed, database from migrations", ROUTES, harness.ROOT / "migrations", panel)
    sys.exit(0 if ok else 1)
