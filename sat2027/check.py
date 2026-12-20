"""Cross-check the paper, its Overleaf inputs and the PAR-2 experiment archive."""
import re
import subprocess
import sys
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
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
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

    labels = re.findall(r"\\label\{([^}]+)\}", source)
    refs = re.findall(r"\\(?:eq)?ref\{([^}]+)\}", source)
    require(len(set(labels)) == len(labels) and set(refs) <= set(labels),
            "Unresolved or duplicate manuscript labels")
    keys = {k for group in re.findall(r"\\cite(?:\[[^\]]+\])?\{([^}]+)\}", source)
            for k in group.split(",")}
    bib = (HERE / "refs.bib").read_text(encoding="utf-8")
    entries = re.findall(r"^@\w+\{([^,]+),", bib, re.M)
    require(len(entries) == len(set(entries)) and keys == set(entries),
            "Bibliography and citation keys differ")
    for name, count in (("table", 3), ("theorem", 13), ("proof", 13), ("equation", 14)):
        require(source.count("\\begin{" + name + "}") == count,
                f"Wrong number of {name} environments")
    print(f"PASS  {len(refs)} references and {len(entries)} bibliography entries")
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
    with ZipFile(HERE / "SAT2027_F5_Overleaf.zip") as archive:
        require(len(archive.namelist()) == len(inputs) + 1 and
                set(archive.namelist()) == inputs | {"README.md"},
                "Overleaf file list differs from the paper source list")
        for name in sorted(inputs | {"README.md"}):
            require(archive.read(name) == (HERE / name).read_bytes(),
                    f"{name} differs from the Overleaf copy")
    framework = STUDY / "framework_src"
    require((framework / "figure.tex").read_text(encoding="utf-8").strip() in source,
            "Figure 2 caption differs from the manuscript")
    for ext in ("pdf", "svg"):
        name = "framework." + ext
        require((framework / name).read_bytes() == (STUDY / "plots" / name).read_bytes(),
                f"Framework source differs from {name}")
    for script in ("experiments/check_paper.py", "example_291/read.py",
                   "figure_checks/selection.py",
                   "framework_src/check_example.py", "framework_src/check_counts.py",
                   "experiments/check_tight.py", "experiments/check_scope.py"):
        subprocess.run([sys.executable, "-B", script], cwd=STUDY, check=True)

    check = subprocess.run([sys.executable, "-B", "experiments/five.py"],
                           cwd=STUDY, check=True, stdout=subprocess.PIPE, text=True)
    print("\n".join(check.stdout.splitlines()[-2:]))

    # Compare the displayed columns with the counts recomputed from the five input tables.
    output = subprocess.check_output([sys.executable, "-B", "experiments/fixed_summary.py"],
                                     cwd=STUDY, text=True)
    counts = re.findall(r"^([A-Za-z]+)\s+(\d+)\s+(\d+)$", output, re.M)
    readme = (HERE.parent / "README.md").read_text(encoding="utf-8")
    displayed = re.findall(r"^\| (\w+) · [^|]+ \| (\d+) / 72 \| (\d+) / 72 \|$", readme, re.M)
    require(len(counts) == 6 and counts == displayed, "README table differs from the study")
    print("PASS  README and fixed_72.csv agree with the six rules at K.")
    print(f"PASS  F5 PDF and source archive checksums, {len(inputs)+1} source files, "
          f"{len(figures)} figures and three tables.")


if __name__ == "__main__":
    main()
