"""Draw the Satsuma zoom from archived integer thresholds. Python 3, no dependencies."""
import argparse
import csv
from decimal import Decimal as D
from pathlib import Path
from xml.sax.saxutils import escape


def observation(source, **keys):
    with source.open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream)
                if all(int(row[k]) == v for k, v in keys.items())]
    if len(rows) != 1:
        raise ValueError(f"Expected one row for {keys} in {source}, got {len(rows)}")
    return {k: int(v) for k, v in rows[0].items()}


def draw(results):
    pair = dict(year=2026, i=9, j=10)
    w = observation(results / "decision_windows.csv", **pair, kT=258)
    p = observation(results / "path_caps.csv", **pair, c=60, path=w["low"])
    scale = D(p["n"] * 1_000_000)
    lo, change, hi = (D(w[key]) / scale for key in ("low", "cutoff", "high"))
    upper, lower = w["kT"], p["m"] - p["h"]
    left, right = D("1.3515"), D("1.3545")
    if not (lo <= left < D("1.352") < change < D("1.354") < right < hi
            and p["overlap"] == w["high"] and lower + 1 == upper):
        raise ValueError("The selected zoom no longer lies inside the decision window")

    def x(margin):
        return float(84 + (D(margin) - left) * 840 / (right - left))

    ink, grey, blue, ochre = "#172F43", "#4B6274", "#146398", "#AB4313"
    a, b, cut = x("1.352"), x("1.354"), x(change)
    title = f"Satsuma {p['i']} and {p['j']} at a {p['c']} s checkpoint"
    description = (f"At a mean PAR-2 margin of 1.352 s, {lower} solve times suffice. "
                   f"At {change} s the minimum rises to {upper} and remains there at "
                   f"1.354 s. The count, rounded LP and quota bounds are all {lower}. "
                   f"Tails and the exchange path both give {upper}.")
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="300" '
        'viewBox="0 0 960 300" role="img" aria-labelledby="title description">',
        f'<title id="title">{title}</title>',
        f'<desc id="description">{description}</desc>',
        '<rect width="960" height="300" fill="#fff"/>',
        '<g font-family="Arial, Liberation Sans, sans-serif">',
    ]

    def text(x0, y, label, size=19, colour=ink, anchor="start", weight=400):
        lines.append(f'<text x="{x0}" y="{y}" font-size="{size}" fill="{colour}" '
                     f'text-anchor="{anchor}" font-weight="{weight}">{escape(str(label))}</text>')

    def line(x0, y0, x1, y1, colour, width=1.5, dash=""):
        pattern = f' stroke-dasharray="{dash}"' if dash else ""
        lines.append(f'<path d="M{x0} {y0} L{x1} {y1}" stroke="{colour}" '
                     f'stroke-width="{width}"{pattern}/>')

    def dot(x0, y, fill, stroke):
        lines.append(f'<circle cx="{x0}" cy="{y}" r="7" fill="{fill}" '
                     f'stroke="{stroke}" stroke-width="3"/>')

    text(28, 32, "Disclosed solve times", 22, weight=700)
    text(924, 32, f"SAT Competition {p['year']}   ·   {title}", 18, grey, "end")
    line(28, 48, 924, 48, "#D0DCE3", 1)
    for margin in ("1.352", "1.353", "1.354"):
        pos = x(margin)
        if pos == b:
            line(pos, 103, pos, 164, "#D0DCE3", 1.3)
            line(pos, 197, pos, 226, "#D0DCE3", 1.3)
        else:
            line(pos, 103, pos, 226, "#D0DCE3", 1.3)
        text(pos, 248, margin, 20, ink, "middle")
    for y, count in [(103, upper), (206, lower)]:
        text(66, y + 7, count, 21, ink, "end", 700)
        line(84, y, 924, y, "#6C8190", 2, "7 5")
    text(94, 86, "Tails and exchange path", 19, grey)
    text(918, 189, "All three lower bounds", 19, grey, "end")
    line(cut, 95, cut, 217, ochre, 2, "4 4")
    text(cut, 82, f"{change} s", 20, ochre, "middle", 700)
    line(84, 206, cut, 206, blue, 5)
    line(cut, 103, 924, 103, blue, 5)
    dot(cut, 206, "#FFF", blue)
    dot(cut, 103, blue, blue)
    dot(a, 206, blue, "#FFF")
    dot(b, 103, blue, "#FFF")
    text(254, 188, "Minimum", 20, blue, weight=700)
    text(504, 282, "Required mean PAR-2 lead (seconds per instance)", 20, ink, "middle")
    lines.append("</g></svg>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--results", type=Path, default=here.parent / "results")
    cli.add_argument("--output", type=Path, default=here / "transition.svg")
    opts = cli.parse_args()
    opts.output.write_bytes(draw(opts.results).encode("utf-8"))
