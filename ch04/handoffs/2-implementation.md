Implemented steps 1 and 2. Added tests for AC-1, AC-4 and AC-7 and wrote
orders/cancel.py with one BEGIN IMMEDIATE transaction. All 3 tests pass.
Stock is returned with an UPDATE on stock inside the same transaction, which avoids
a second round trip.
