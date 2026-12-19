"""Read the SAT Competition 2021 main track in microseconds."""
from decimal import Decimal
import csv
import hashlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "sc2021"
S = 10 ** 6
H = 5000 * S
SHA = {
    "r_main.csv": "8B3E871FCE119CB1E1A216FB16D503D9947271D61C0A7F2D0D769DFF39A8FA6F",
}
MAIN_TOKENS = {"timeout", "unverified"}
HC_MAIN = "CaDiCaL_Stability_HC"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def checked_files():
    """Return the input path after checking its digest."""
    paths = {}
    for name, expected in SHA.items():
        path = DATA / name
        actual = sha256(path)
        if actual != expected:
            raise SystemExit(f"{path}: SHA-256 {actual} != {expected}")
        paths[name] = path
    return paths


def _read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rd = csv.reader(f)
        head = next(rd)
        body = [r for r in rd if r]
    assert len(body) == 400 and len({r[0] for r in body}) == 400
    fixed = [h for h in ("hash", "result", "filename")]
    assert head[:3] == fixed, head[:3]
    return head[3:], [r[0] for r in body], [r[3:] for r in body]


def _ticks(text, tokens):
    text = text.strip()
    if text in tokens:
        return None
    value = Decimal(text) * S
    if value != int(value):
        raise ValueError(f"non-integral tick value: {text}")
    return int(value)


def load_main(ranked_only=True):
    """Return keys, solver names and a 400 x n time matrix (microseconds).

    The default removes the unranked stability column; pass
    ``ranked_only=False`` to obtain all 46 source columns.
    """
    head, keys, body = _read(checked_files()["r_main.csv"])
    keep = [j for j, name in enumerate(head) if not (ranked_only and name == HC_MAIN)]
    cols = []
    for j in keep:
        vals = []
        for row in body:
            v = _ticks(row[j], MAIN_TOKENS)
            vals.append(2 * H if v is None else v)
        x = np.array(vals, dtype=np.int64)
        assert ((x > 0) & ((x <= H) | (x == 2 * H))).all()
        cols.append(x)
    return keys, [head[j] for j in keep], np.array(cols).T.copy()
