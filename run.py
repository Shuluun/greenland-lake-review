"""Reproduce the main comparison without changing tracked inputs or reference results."""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    "src/pilot.py",
    "tests/verify.py",
    "src/distances.py",
    "src/thin.py",
    "src/space.py",
    "src/restore.py",
    "src/attribution.py",
    "tests/verify_dates.py",
    "tests/validate_spatial.py",
    "src/summarize.py",
    "src/figure.py",
    "tests/verify_summary.py",
]


def validate():
    for line in (ROOT / "data/SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        path = ROOT / "data" / name
        if (
            path.is_symlink()
            or not path.is_file()
            or hashlib.sha256(path.read_bytes()).hexdigest() != digest
        ):
            raise ValueError(f"Input mismatch: {name}")
    print("Verified bundled input hashes.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check input hashes and published summary only.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "build" / "main",
        help="Write to a new or empty directory (default: build/main).",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Do not disable Python assertions.")
    validate()
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        PYTHONDONTWRITEBYTECODE="1",
        MKL_NUM_THREADS="1",
    )

    def execute(script, here):
        print(f">> {script}", flush=True)
        subprocess.run(
            [sys.executable, str(ROOT / script)], cwd=here, env=env, check=True
        )

    if args.check:
        execute("tests/verify_summary.py", ROOT / "results")
        return
    out = args.output.resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("Output directory is not empty. Choose a new path with --output.")
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(prefix="lake-review-") as tmp:
        wd = Path(tmp)
        shutil.copytree(ROOT / "data", wd, dirs_exist_ok=True)
        for script in SCRIPTS:
            execute(script, wd)
        for path in wd.iterdir():
            if path.is_file() and path.name not in {
                p.name for p in (ROOT / "data").iterdir()
            }:
                shutil.copy2(path, out / path.name)
    print(f"Wrote results to {out}")


if __name__ == "__main__":
    main()
