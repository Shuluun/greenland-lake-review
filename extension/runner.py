"""Recreate the existing scalar inputs, then run the basin and date experiments."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parent
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--output", type=Path, default=root / "build" / "extension")
p.add_argument(
    "--raw", type=Path, help="Include the optional 2022 proxy with external MAT files."
)
p.add_argument(
    "--geus", type=Path, help="CSV of 2022 basin memberships derived by assign.py."
)
a = p.parse_args()
if bool(a.raw) != bool(a.geus):
    p.error("Use --raw and --geus together.")
if not __debug__:
    p.error("Enable assertions.")
dest = a.output.resolve()
if dest.exists() and any(dest.iterdir()):
    p.error("Choose an empty output directory")
dest.mkdir(exist_ok=True, parents=True)
env = dict(
    os.environ,
    OPENBLAS_NUM_THREADS="1",
    OMP_NUM_THREADS="1",
    MKL_NUM_THREADS="1",
    PYTHONDONTWRITEBYTECODE="1",
)
subprocess.run([sys.executable, str(root / "run.py"), "--check"], env=env, check=True)
with tempfile.TemporaryDirectory() as t:
    wd = Path(t)
    shutil.copytree(root / "data", wd, dirs_exist_ok=True)
    for file in ["pilot.py", "distances.py"]:
        subprocess.run(
            [sys.executable, str(root / "src" / file)], cwd=wd, env=env, check=True
        )
    args = [str(a.raw.resolve()), str(a.geus.resolve())] if a.raw else []
    subprocess.run(
        [sys.executable, str(here / "experiment.py"), str(dest), *args],
        cwd=wd,
        env=env,
        check=True,
    )

subprocess.run(
    [sys.executable, str(here / "verify.py"), str(dest)], env=env, check=True
)
