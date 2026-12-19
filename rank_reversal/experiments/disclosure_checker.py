"""A small binding for the exact integer search in disclosure_bounds.cpp."""
from contextlib import contextmanager
import ctypes as ct
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


@contextmanager
def integer_checker():
    """Compile the checker locally. No binary or .NET installation is required."""
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "bounds.so"
        flags = ["-dynamiclib"] if sys.platform == 'darwin' else ["-shared"]
        cmd = [os.environ.get("CXX", "c++"), "-std=c++17", "-O3", "-fPIC", *flags,
               str(Path(__file__).with_name("disclosure_bounds.cpp")), "-o", str(target)]
        subprocess.run(cmd, check=True)
        native = ct.CDLL(str(target))
        i, ptr, steps_type = ct.c_int, ct.c_void_p, ct.c_longlong
        native.possible.argtypes = [i, i, ptr, i, ptr, i, ct.POINTER(steps_type), ptr]
        native.possible.restype = i

        def witness(m, q, x, y):
            """Return q hidden column indices, or None after exclusion.

            Each row is [maximum loss, loss_0, ..., loss_(m-1)]. A subset
            must fit at least one row on each side. Rectangle relaxation
            requires both the loss bounds and the loss columns to increase
            weakly down each matrix. Single-row tests satisfy this directly.
            """
            assert 0 <= m <= 800 and 0 <= q <= m + 1
            a, b = (np.ascontiguousarray(z, dtype=np.int64) for z in (x, y))
            for mat in (a, b):
                assert mat.ndim == 2 and mat.shape[1] == m + 1 and len(mat) <= 5000
                assert (mat >= 0).all() and (mat[:, 0] <= 10**13).all()
                assert (mat[:, 1:] <= 10**10).all()
                assert (mat[1:] >= mat[:-1]).all()
            if q > m:
                return None
            steps = steps_type()
            ids = np.full(q, -1, dtype=np.int32)
            result = native.possible(m, q, a.ctypes.data, len(a), b.ctypes.data, len(b),
                                     ct.byref(steps), ids.ctypes.data)
            if result < 0:
                raise RuntimeError("Integer search reached work limit or failed")
            if result == 0:
                return None
            assert len(set(ids)) == q and (ids >= 0).all() and (ids < m).all()
            for mat in (a, b):
                assert (mat[:, ids + 1].sum(1) <= mat[:, 0]).any()
            return set(ids.tolist())

        yield witness


def optimum(witness, x, y, r, s, lower, upper):
    """Obtain an exact integral cover and exclude all smaller covers."""
    m = len(x)
    a = np.r_[int(x.sum()) - r, x][None, :]
    b = np.r_[int(y.sum()) - s, y][None, :]
    assert 0 <= lower <= upper <= m
    while lower < upper:
        mid = (lower + upper) // 2
        if witness(m, m - mid, a, b) is None:
            lower = mid + 1
        else:
            upper = mid
    hidden = witness(m, m - lower, a, b)
    assert hidden is not None
    assert lower == 0 or witness(m, m - lower + 1, a, b) is None
    return set(range(m)) - hidden
