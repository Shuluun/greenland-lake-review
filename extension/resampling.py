"""Count selections under repeated basin draws without copying whole lakes."""

import numpy as np


def selected(w, budget, ranking):
    q = w[:, ranking]
    room = budget[:, None] - q.cumsum(axis=1, dtype=np.int32) + q
    take = np.minimum(q, np.maximum(room, 0))
    assert np.array_equal(take.sum(axis=1), budget)
    return take[:, np.argsort(ranking)]


def check():
    # Explicit expansion is slower but independent of the cumulative cutoff algorithm.
    rng = np.random.default_rng(340682)
    for _ in range(200):
        n = int(rng.integers(10, 120))
        cluster = rng.integers(0, 8, size=n)
        rank = rng.permutation(n)
        w = rng.multinomial(8, np.ones(8) / 8, size=100)[:, cluster]
        k = w.sum(1) // 10
        got = selected(w, k, rank)
        for i in range(len(w)):
            direct = np.repeat(rank, w[i, rank])[: k[i]]
            assert np.array_equal(got[i], np.bincount(direct, minlength=n))
    print("20,000 weighted rank checks passed.")


if __name__ == "__main__":
    check()
