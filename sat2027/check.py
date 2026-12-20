"""Cross-check the paper, its Overleaf inputs and the PAR-2 experiment archive."""
import re, subprocess, sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "rank_reversal"


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def table(path):
    # The manuscript inserts thin spaces in thousands, e.g. 88\,249.
    return path.read_text(encoding="utf-8").replace(r"\,", "")


def main():
    checks = (HERE / "SHA256SUMS").read_text().splitlines()
    require(len(checks) == 2, "Expected PDF and Overleaf checksums")
    for line in checks:
        expected, name = line.split("  ", 1)
        require(sha256((HERE / name).read_bytes()).hexdigest() == expected,
                f"Checksum mismatch for {name}")

    source = "\n".join((HERE / name).read_text(encoding="utf-8")
                       for name in ("main.tex", "appendices.tex"))
    figures = re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}", source)
    tables = re.findall(r"\\tablerows\{([^}]+)\}", source)
    require(len(set(figures)) == len(figures) == 10, "Expected ten figures")
    require(len(set(tables)) == len(tables) == 1, "Expected appendix table")

    for name in figures:
        require((HERE / name).read_bytes() == (STUDY / "plots" / name).read_bytes(),
                f"{name} differs from the archived plot")
    for stem in tables:
        path = Path("tables") / f"{stem}.tex"
        require(table(HERE / path) == table(STUDY / path),
                f"{path} differs from the experimental table")

    inputs = {"main.tex", "appendices.tex", "refs.bib", "lipics-v2021.cls",
              "cc-by.pdf", "lipics-logo-bw.pdf", "LICENSE.md", *figures}
    inputs.update(f"tables/{stem}.tex" for stem in tables)
    with ZipFile(HERE / "SAT2027_F4_Overleaf.zip") as archive:
        require(set(archive.namelist()) == inputs | {"README.md"},
                "Overleaf file list differs from the paper source list")
        for name in sorted(inputs | {"README.md"}):
            require(archive.read(name) == (HERE / name).read_bytes(),
                    f"{name} differs from the Overleaf copy")
    subprocess.run([sys.executable, "-B", str(STUDY / "experiments/check_paper.py")], check=True)
    subprocess.run([sys.executable, "-B", str(STUDY / "example_291/read.py")], check=True)
    print(f"PASS  F4 PDF and source archive checksums, {len(inputs)+1} source files, "
          f"{len(figures)} figures and three tables.")


if __name__ == "__main__":
    main()
