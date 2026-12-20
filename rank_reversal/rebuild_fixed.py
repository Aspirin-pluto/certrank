"""Rebuild the fixed-timeout study in an empty workspace, then check its outputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory, mkdtemp
import time

ROOT = Path(__file__).resolve().parent
TABLES = ("direct_fixed", "record_curve", "three_blocks", "local_records",
          "flexible", "fragmentation", "ceiling_blocks", "three_loss",
          "tolerance", "cent", "stability")
OUTPUTS = (*(f"audit/{name}.csv" for name in TABLES),
           "results/fixed_72.csv", "audit/trace291.json",
           "plots/selection.tex", "example_291/certificate.json", "audit/report_records.txt")


def prepare(work):
    """Only source code and raw inputs enter the computation."""
    for folder in ("experiments", "code", "par2", "example_291", "lp"):
        for source in (ROOT / folder).rglob("*"):
            if source.suffix in (".py", ".cpp", ".h", ".hpp"):
                target = work / source.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
    shutil.copyfile(ROOT / "plate.py", work / "plate.py")
    shutil.copytree(ROOT / "data/raw", work / "data/raw")
    for name in ("audit", "results", "plots"):
        (work / name).mkdir()


def solve(work, workers):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", TEX_ONLY="1")

    def run(name, *args, save=None):
        start = time.monotonic()
        script = name if "/" in name else "experiments/" + name
        print("Running " + " ".join((script, *args)), flush=True)
        process = subprocess.run([sys.executable, "-B", script + ".py", *args],
                                 env=env, cwd=work, stdout=subprocess.PIPE)
        if process.returncode:
            sys.stderr.buffer.write(process.stdout)
            raise SystemExit(f"{script} failed (exit {process.returncode})")
        if save:
            (work / save).write_bytes(process.stdout)
        elif name in ("check_paper", "fixed_summary"):
            print(process.stdout.decode().strip())
        print(f"  {script} passed in {time.monotonic() - start:.1f} s", flush=True)

    # One search finds the minimum at two thresholds. The other computes
    # the best lead at each length. They share no intermediate results.
    with ThreadPoolExecutor(max_workers=1) as pool:
        curve = pool.submit(run, "records")
        run("direct_fixed")
        run("three_blocks")
        curve.result()
        ceilings = pool.submit(run, "ceiling_blocks", "--workers", str(workers))
        run("local_records")
        run("flexible")
        run("fragmentation")
        run("three_loss")
        run("tolerance")
        run("cent")
        run("check_precision")
        ceilings.result()

    run("trace291", save="audit/trace291.json")
    run("record_plot")
    run("example_291/make")
    run("example_291/read")
    run("fixed_summary", "--write")
    run("check_three")
    run("five")
    run("case291")
    run("report_records", save="audit/report_records.txt")

    # Only now can the checker read the paper. No stored timings are used.
    (work.parent / "sat2027").mkdir()
    shutil.copyfile(ROOT.parent / "sat2027/main.tex", work.parent / "sat2027/main.tex")
    run("check_paper", "--recomputed")


def compare(work):
    """Check even a source-only checkout if the reference digests remain."""
    digests = {}
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if name in digests:
            raise SystemExit(f"Duplicate digest for {name}")
        digests[name] = digest
    for name in OUTPUTS:
        data = (work / name).read_bytes()
        if sha256(data).hexdigest() != digests.get(name):
            raise SystemExit(f"Rebuild differs from SHA256SUMS for {name}")
        if (ROOT / name).exists() and (ROOT / name).read_bytes() != data:
            raise SystemExit(f"Working copy differs from rebuilt {name}")
    for name, digest in digests.items():
        if name.startswith("data/raw/") and sha256((work / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Raw input changed: {name}")


def main():
    if not __debug__:
        raise SystemExit("Enable Python assertions for the rebuild.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2, help="parallel ceiling searches")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    start = time.monotonic()
    with TemporaryDirectory() as tmp:
        work = Path(tmp) / "rank_reversal"
        prepare(work)
        solve(work, args.workers)
        compare(work)
        out = ROOT.parent / "build/fixed"
        out.mkdir(parents=True, exist_ok=True)
        dest = Path(mkdtemp(prefix="run-", dir=out))
        for name in OUTPUTS:
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(work / name, dest / name)
    print("PASS Fixed: 601 tasks, 16,106 budget rows, Tables 1–2, Figure 1 source and certificate.")
    print(f"Verified files in {dest} ({time.monotonic() - start:.1f} s)")


if __name__ == "__main__":
    main()
