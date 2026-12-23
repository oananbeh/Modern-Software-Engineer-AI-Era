"""Grade every candidate with both graders (Listing: naive vs hardened)."""
import shutil
from candidates import CANDIDATES
from grade import workspace, naive, hardened

SEED = 20261111
print(f"{'task':22}{'candidate':15}{'naive':7}{'hardened':9}reason")
for task, cands in CANDIDATES.items():
    for name, files in cands.items():
        ws = workspace(files)
        ok_naive = naive(ws, task)
        ok, reasons = hardened(ws, task, SEED)
        print(f"{task:22}{name:15}{'PASS' if ok_naive else 'fail':7}{'PASS' if ok else 'fail':9}"
              f"{reasons[0] if reasons else ''}")
        shutil.rmtree(ws)
