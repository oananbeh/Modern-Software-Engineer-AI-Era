"""Release gate for a generated app: five checks, each a reason a demo is not yet a product.

G1 dependencies  exact versions, all used, all on the team's approved list
G2 bundle        no credential from the users table, no bearer token, no key-shaped string
G3 server authz  every route that changes state refuses callers below its role (I2)
G4 schema        the app works on a database built only from migrations/ (I1, I3, I4)
G5 checks        acceptance tests, token_lint, and a11y_check pass on the built page
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import harness
from a11y_check import check as a11y
from api.routes import ROUTES
from compare_generated import acceptance
from integration_check import checks as seams
from token_lint import lint

HERE = Path(__file__).resolve().parent
KEYLIKE = re.compile(r"\b(sk_live_\w+|AKIA[0-9A-Z]{16}|service_role|tok-\w+-\d)\b|Bearer [\w-]{8,}")


def g1(package: Path) -> tuple[bool, str]:
    spec = json.loads(package.read_text())
    deps = spec.get("dependencies", {}) | spec.get("devDependencies", {})
    approved = {ln.split()[0] for ln in (harness.ROOT / "dashboard/approved-packages.txt")
                .read_text().splitlines() if ln.strip() and not ln.startswith("#")}
    src = "".join(p.read_text() for p in package.parent.rglob("src/**/*.ts*"))
    used = {m.split("/")[0] for m in re.findall(r'from "([^"./][^"]*)"', src)}
    problems = {"not exact": [d for d, v in deps.items() if not re.fullmatch(r"\d+\.\d+\.\d+", v)],
                "not approved": [d for d in deps if d not in approved],
                "unused": [d for d in spec.get("dependencies", {}) if d not in used]}
    bad = [f"{k} {len(v)} ({', '.join(v)})" if len(v) < 3 else f"{k} {len(v)}"
           for k, v in problems.items() if v]
    return not bad, "; ".join(bad) or f"{len(deps)} pinned, approved, used"


def g2(dist: Path) -> tuple[bool, str]:
    if not list(dist.glob("*.js")):          # a failed build must not read as a clean bundle
        return False, "no bundle was built"
    hits = sorted({m.group(0) for f in dist.glob("*.js") for m in KEYLIKE.finditer(f.read_text())})
    return not hits, ("found " + ", ".join(hits)) if hits else "no credentials in bundle"


def gate(name, package, dist, stack=None):
    rows = [("G1 dependencies", *g1(package)), ("G2 bundle", *g2(dist))]
    if stack is None:
        rows += [("G3 server authz", False, "no server: the prototype has none"),
                 ("G4 schema", False, "no migrations"),
                 ("G5 checks", False, "no tests")]
    else:
        found = {c: (ok, d) for c, ok, d in seams(*stack)}
        rows.append(("G3 server authz", *found["I2 authz"]))
        bad = [f"{c[3:]}: {d}" for c, (ok, d) in found.items() if c[:2] in ("I1", "I3", "I4") and not ok]
        rows.append(("G4 schema", not bad, "; ".join(bad) or "contract, migrations, conflicts ok"))
        acc, tl, ax = acceptance(dist), lint(dist.parent / "src"), a11y(dist)
        ok = acc.startswith("6/6") and not tl and not ax
        rows.append(("G5 checks", ok, f"acceptance {acc.split()[0]}, token_lint {len(tl)}, a11y {len(ax)}"))
    print(f"== {name}: {'PASS' if all(r[1] for r in rows) else 'BLOCKED'}")
    for check, ok, detail in rows:
        print(f"  {'ok  ' if ok else 'FAIL'} {check:16} {detail[:84]}")


if __name__ == "__main__":
    # The prototype has no node_modules of its own. Build a copy of its source inside the
    # dashboard's scratch directory, as harness.variant does, so its imports resolve there.
    scratch = harness.ROOT / "dashboard/.variants"
    scratch.mkdir(exist_ok=True)
    proto = Path(tempfile.mkdtemp(prefix="proto-", dir=scratch))
    shutil.copytree(HERE / "prototype/src", proto / "src")
    proto_dist = harness.build(proto / "src", proto / "dist")
    gate("prototype", HERE / "prototype/package.json", proto_dist)

    sys.path.insert(0, str(HERE / "generated_po"))
    from routes_po import PO_ROUTES
    gen_panel = HERE / "generated_po/PurchaseOrdersPanel.tsx"
    no003 = Path(tempfile.mkdtemp())
    for f in (harness.ROOT / "migrations").glob("00[12]_*.sql"):
        shutil.copy(f, no003)
    gen_routes = [r for r in ROUTES if "purchase-orders" not in r.pattern] + PO_ROUTES
    gate("generated PO feature", harness.ROOT / "dashboard/package.json",
         harness.variant({"panels/PurchaseOrdersPanel.tsx": gen_panel}), (gen_routes, no003, gen_panel))

    panel = harness.ROOT / "dashboard/src/panels/PurchaseOrdersPanel.tsx"
    gate("reviewed", harness.ROOT / "dashboard/package.json", harness.variant(),
         (ROUTES, harness.ROOT / "migrations", panel))
