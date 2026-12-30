"""How far are scores from solving their own equation? Independent of every library tested."""
import numpy as np
import scipy.sparse as sp


def load_bgraph(path):
    """(vertices, offsets, targets) of a .bgraph file."""
    raw = np.memmap(path, dtype=np.uint8, mode="r")
    n, m = (int(x) for x in np.frombuffer(raw[8:24], dtype="<u8"))
    at = 32 + 8 * (n + 1)
    return n, np.frombuffer(raw[32:at], dtype="<u8").astype(np.int64), np.frombuffer(raw[at:at + 4 * m], dtype="<u4").astype(np.int32)


class Reference:
    def __init__(self, n, off, dst):
        self.n = n
        self.linked = np.diff(off) + np.bincount(dst, minlength=n) > 0
        self.out = sp.csr_array((np.ones(len(dst)), dst, off), shape=(n, n))
        self.into = self.out.T.tocsr()
        degree = np.diff(off).astype(float)
        self.sink = degree == 0
        self.share = np.divide(1, degree, where=~self.sink, out=np.zeros(n))

    def error(self, algo, x, linked=False):
        """Apply the defining equation once more: how much moves, as a share of the total?

        linked: the library left out the vertices without edges, so they are not part of its graph."""
        if algo == "pagerank":
            y = 0.85 * (self.into @ (x * self.share)) + (0.15 * x.sum() + 0.85 * x[self.sink].sum()) / (self.linked.sum() if linked else self.n)
            if linked:
                y[~self.linked] = 0
        elif algo == "hits":
            y = self.out @ (self.into @ x)
        else:
            y = self.into @ x
        return float(np.abs(y / y.sum() - x / x.sum()).sum())
