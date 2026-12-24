# Companion code for *The Modern Software Engineer in the AI Era*

**Directing AI Agents to Build, Test, Verify, Secure, and Operate Software**, by Obieda Ananbeh

Everything here runs on Python 3.12 or later with `pytest` and `ruff` installed
(`pip install pytest ruff mcp==2.3.0`). Chapter 8 also needs Node 22 and Chrome.

The code in this folder, including StockRoom's history in `stockroom.bundle`, is released
under the MIT License (see `LICENSE`). The book's text and figures are not covered by it.

## Slides for instructors

The [Releases page](https://github.com/oananbeh/Modern-Software-Engineer-AI-Era/releases) has one
PowerPoint deck per chapter, with a teaching goal, the book section, and, for most slides, a
question for the class in the speaker notes. The slides are not covered by the MIT License. They are
© 2026 Obieda Ananbeh, licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): you may use and adapt them for
noncommercial purposes, with credit, and share your version under the same license.

## Layout

| Path | What it is |
|---|---|
| `stockroom/` | StockRoom, the running example, in its latest state (end of Chapter 8) |
| `stockroom.bundle` | StockRoom's git history, with one tagged checkpoint per stage of the book |
| `checkpoint.sh` | Checks a checkpoint out of the bundle as `stockroom-chNN/` |
| `tinyagent/` | The coding agent built in Chapter 2 and extended through Chapter 6 |
| `chNN/` | Scripts that produce the listings in Chapter NN |
| `ch09/stockroom/`, `ch10/base/` | Small self-contained packages for the operations and evaluation chapters |

## One codebase, checked out per chapter

StockRoom changes as the book goes on, so a listing can only be reproduced against the code
as it stood in that chapter. The history is in `stockroom.bundle`:

| Checkpoint | Used by | Creates | Adds |
|---|---|---|---|
| `ch05` | Chapters 1 to 5 | `stockroom-ch05` (with branch `agent/order-total`) | inventory, MCP servers, orders and cancellation, agent configuration, `tools.check` |
| `ch06` | Chapter 6 | `stockroom-ch06`, `stockroom-ch06-fixed` | pricing and line totals, order lookup, `list_products`, three seeded orders |
| `ch07` | Chapter 7 | `stockroom-ch07`, `stockroom-ch07-agent`, `stockroom-ch07-incident` | stock ledger, returns spec and branch, `REVIEW.md`, `tools/rules.py`, admin, reorder job, docs |
| `ch08` | Chapter 8 | `stockroom-ch08` | HTTP API, schema moved into `migrations/`, generated dashboard, contracts, UI tests, demo catalog |

```sh
sh checkpoint.sh ch06        # rebuilds stockroom-ch06 from the bundle
```

Rerunning the command rebuilds the checkpoint; edits made inside it are discarded (the
dashboard's installed npm packages in `stockroom-ch08` are kept). The
checkpoint directories are generated and are not part of the companion files. Chapters 1 to 5
share one checkpoint because their separate states were not kept when they were written.
Each later checkpoint passes every earlier chapter's tests.

To change StockRoom: clone the bundle, commit, move or add the tag, run
`git bundle create ../stockroom.bundle --all`, and copy the new `main` over `stockroom/`.
`run_all.sh` fails if `stockroom/` and the newest checkpoint differ.

## Running a chapter's listings

```sh
bash run_all.sh        # checks out every checkpoint, then runs every chapter's scripts
```

Per chapter (run `sh checkpoint.sh chNN` first; the `run_all.sh` scripts do it for you):

- **1**: `python3 ch01/bpe.py`, `sampling.py`, `select_by_tests.py`, and
  `check_imports.py ch01/generated_search.py` (`generated_search.py` is meant to fail to import);
  in `stockroom-ch05/`: `python3 -m pytest -q tests/test_inventory.py`.
- **2**: in `tinyagent/`: `python3 -m pytest -q`; in `stockroom-ch05/`:
  `python3 -m pytest -q tests/test_inventory.py tests/test_mcp_server.py`,
  `python3 scripts/compare_servers.py`, `python3 scripts/wire_demo.py`.
- **3**: `bash ch03/run_all.sh`.
- **4**: from `ch04/`: `context_cost.py ../stockroom-ch05 40`, `hook_demo.py`, `split_budget.py`,
  `handoff_check.py handoffs/spec.md handoffs/1-plan.md handoffs/2-implementation.md`;
  from `stockroom-ch05/`: `python3 ../ch04/memory_check.py .`
- **5**: from `ch05/`: `review_pack.py ../stockroom-ch05 ../stockroom-ch05/briefs/order-total.md
  agent/order-total`, `parallel_demo.py`, `permission_demo.py`, `autonomy_cost.py`,
  `error_feedback.py`, `terminal_demo.py`. The sandbox half of `permission_demo.py` needs Linux
  with unprivileged user namespaces.
- **6**: `bash ch06/run_all.sh`; recorded output is in `ch06/*.out`.
- **7**: `sh ch07/run_all.sh`; recorded output is in `ch07/outputs.txt`.
- **8**: needs Node 22, Chrome, and Python 3.12 or later with `pytest` and `playwright==1.63.0`
  (use a virtual environment so `python3` and `pip` are the same interpreter).
  `sh checkpoint.sh ch08`, `npm install` once in `stockroom-ch08/dashboard`, then `bash ch08/run_all.sh`.
- **9**: `bash ch09/run_all.sh`. It replays the recorded night in `telemetry/otel.jsonl`;
  `REGENERATE=1` records a new one, and the numbers then shift slightly.
- **10**: `bash ch10/run_all.sh`.

Chapter 5's sandbox needs Linux with unprivileged user namespaces. On macOS its two tests are
skipped; `ch05/SANDBOX-LINUX.md` shows how to run and check them in a Linux VM
(`bash ch05/verify_sandbox.sh`).

## Seeded defects

Kept on purpose and named in the text; tests marked `xfail(strict=True)` prove each one
still reproduces.

- the race in `reserve_stock` (`stockroom/inventory/stock.py`, Chapter 1)
- the SQL built with an f-string in `search_products` (`stockroom/inventory/products.py`, Chapter 1)
- the same injection reached through `wrapper_server.py` (Chapter 2)
- the boundary in `line_total` (`stockroom/orders/pricing.py`, Chapter 6; fixed on branch `ch06-fixed`)
- three defects in `return_line` on the `agent/returns` branch, and the NULL threshold in
  `add_product` at tag `incident-reorder` (Chapter 7)
