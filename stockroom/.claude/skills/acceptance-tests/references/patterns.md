# Test patterns for StockRoom acceptance criteria

## Forcing an interleaving (concurrency criteria)
Replace the read step with a version that waits on a `threading.Barrier(2)`, so both
threads read before either writes. Never use `sleep()` to order threads.

    barrier = threading.Barrier(2)
    real = stock._get_available
    def waiting(conn, sku):
        value = real(conn, sku)
        barrier.wait(timeout=5)
        return value
    monkeypatch.setattr(stock, "_get_available", waiting)

Each thread needs its own connection to a file database (`connect(tmp_path / "db")`);
`:memory:` databases are per-connection.

## Failure midway (rollback criteria)
Monkeypatch the second write to raise, call the function, assert it raised, then
assert every table it touches is unchanged.
