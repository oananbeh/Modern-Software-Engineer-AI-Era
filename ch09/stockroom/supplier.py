"""Stub of the supplier's quote API. LATENCY_S is set by the scripts."""
import time

LATENCY_S = 0.05
PRICES = {"PEN-01": 95, "CAP-03": 700, "BAG-04": 900, "MUG-02": 450,
          "TEE-02": 800, "NBK-05": 300}


def quote(sku, qty):
    time.sleep(LATENCY_S)          # network round trip to the supplier
    return PRICES[sku]
