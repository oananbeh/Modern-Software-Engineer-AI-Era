---
name: acceptance-tests
description: Turn acceptance criteria in a StockRoom spec (specs/*.md, lines "- AC-n:") into tagged pytest tests and check traceability. Use when a spec gains a criterion, when asked to write acceptance tests, or before implementing a spec'd change.
---

# Acceptance tests from a spec

1. Find the criteria that have no test yet:
   `python3 .claude/skills/acceptance-tests/scripts/untested.py specs/<feature>.md tests/test_<feature>.py`
   It prints one line per untested criterion, and a pytest stub for each when given `--stub`.
2. For each untested criterion, write one test in `tests/test_<feature>.py`:
   - Decorate it with `@crit("AC-n")` (`crit = pytest.mark.criterion` at the top of the file).
   - Set up state with `place_order`, act once, then assert on stored state
     (stock counts, order status), not only on the return value.
   - If the criterion says "nothing changes", assert the unchanged values explicitly.
3. Concurrency or rollback criteria: read `references/patterns.md` before writing the test.
4. Run the new tests and confirm each FAILS against the current code before any
   implementation exists. A test that passes before the code exists checks nothing.
5. Run `untested.py` again. It must print nothing and exit 0.

Do not change the spec to match a test. If a criterion cannot be tested as written,
stop and report which one and why.
