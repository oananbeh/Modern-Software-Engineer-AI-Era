"""A minimal byte-pair encoding trainer and encoder (Listing 1.1).

Trains merges on a tiny corpus of StockRoom identifiers, then shows how
known and unseen identifiers split into tokens.
"""
from collections import Counter


def train(words: list[str], merges: int) -> list[tuple[str, str]]:
    seqs = [list(w) for w in words]
    rules = []
    for _ in range(merges):
        pairs = Counter(p for s in seqs for p in zip(s, s[1:]))
        if not pairs:
            break
        best = max(pairs, key=pairs.get)
        rules.append(best)
        seqs = [merge(s, best) for s in seqs]
    return rules


def merge(seq: list[str], pair: tuple[str, str]) -> list[str]:
    out, i = [], 0
    while i < len(seq):
        if i + 1 < len(seq) and (seq[i], seq[i + 1]) == pair:
            out.append(seq[i] + seq[i + 1])
            i += 2
        else:
            out.append(seq[i])
            i += 1
    return out


def encode(word: str, rules: list[tuple[str, str]]) -> list[str]:
    seq = list(word)
    for rule in rules:
        seq = merge(seq, rule)
    return seq


if __name__ == "__main__":
    corpus = ["reserve_stock", "release_stock", "get_stock", "stock_level",
              "reserve_order", "cancel_order", "order_total", "search_products"] * 3
    rules = train(corpus, merges=30)
    for w in ["reserve_stock", "restock_order", "reservoir_stockpile", "réserve"]:
        toks = encode(w, rules)
        print(f"{w!r:24} {len(w):2} chars -> {len(toks):2} tokens {toks}")
