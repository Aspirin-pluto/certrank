"""Load the 2021 SAT Competition main-track and cloud-track tables.

The two public CSV files are checked against their stored SHA-256 digests.
Times are returned in microseconds.  ``timeout`` and ``unverified`` on the
main track, and ``timeout`` on the cloud track, are encoded by the released
tables as twice the nominal cap (2H or 2*1000 seconds).  Cloud-track
``memout`` rows have no recorded runtime; callers choose whether these are
treated as at-cap [1000, H] or as unknown [0, H].

The official 2021 result page ranks 45 main-track solvers and six cloud
solvers.  The released tables also contain ``CaDiCaL_Stability_HC`` and the
hors-concours entry ``mallobhc``.  ``load_main`` and ``load_cloud`` therefore
take ``ranked_only`` (default true); the full tables remain available for the
sensitivity analysis.
"""
from decimal import Decimal
import csv
import hashlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "sc2021"
S = 10 ** 6
H = 5000 * S
CLOUD_CAP = 1000 * S
SHA = {
    "r_main.csv": "8B3E871FCE119CB1E1A216FB16D503D9947271D61C0A7F2D0D769DFF39A8FA6F",
    "r_cloud.csv": "49669CC03F4FEDA46CF4A13B610154D3BAB6835CA72464C5FF605DEE381612E9",
}
MAIN_TOKENS = {"timeout", "unverified"}
CLOUD_TOKENS = {"timeout", "memout"}
HC_MAIN = "CaDiCaL_Stability_HC"
HC_CLOUD = "mallobhc"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def checked_files():
    """Return the two paths after checking their published digests."""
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


def load_cloud(ranked_only=True):
    """Return keys, cloud names and raw token rows (400 x n).

    The default removes the hors-concours entry; pass ``ranked_only=False``
    to obtain all seven source columns.
    """
    head, keys, body = _read(checked_files()["r_cloud.csv"])
    keep = [j for j, name in enumerate(head) if not (ranked_only and name == HC_CLOUD)]
    rows = []
    for row in body:
        parsed = []
        for j in keep:
            v = _ticks(row[j], CLOUD_TOKENS)
            parsed.append(row[j].strip() if v is None else v)
        rows.append(parsed)
    return keys, [head[j] for j in keep], rows


def cloud_intervals(raw, memout_at_cap=True):
    """Return lower and upper bounds (ticks) for every cloud cell."""
    lo = []
    hi = []
    for row in raw:
        lrow = []
        urow = []
        for v in row:
            if isinstance(v, int):
                lrow.append(v)
                urow.append(v)
            elif v == "timeout":
                lrow.append(CLOUD_CAP)
                urow.append(H)
            elif v == "memout":
                lrow.append(CLOUD_CAP if memout_at_cap else 0)
                urow.append(H)
            else:
                raise ValueError(v)
        lo.append(lrow)
        hi.append(urow)
    return np.array(lo, dtype=np.int64), np.array(hi, dtype=np.int64)
