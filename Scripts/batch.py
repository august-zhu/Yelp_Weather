"""Download and extract annual files from the published source inventory."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "https://nex-gddp-cmip6.s3.amazonaws.com/"


def process(key, size, output):
    name = Path(key).name
    if (output / Path(name).with_suffix(".csv")).exists():
        return "existing"
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "4",
                "--max-time",
                "600",
                BASE + key,
                "-o",
                path,
            ],
            check=True,
        )
        if path.stat().st_size != size:
            raise ValueError(f"Unexpected download size for {name}")
        subprocess.run(
            [sys.executable, HERE / "extract.py", path, "--output", output], check=True
        )
    return "extracted"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenario",
        required=True,
        choices=["historical", "ssp126", "ssp245", "ssp585", "all"],
    )
    parser.add_argument("--model")
    parser.add_argument("--year", type=int)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--output", type=Path, default=HERE.parent / "Results")
    args = parser.parse_args()
    jobs = []
    for line in (HERE / "sources.txt").read_text().splitlines():
        key, size = line.split()
        _, model, scenario, member, variable, name = key.split("/")
        if args.scenario not in ("all", scenario) or args.model and model != args.model:
            continue
        if args.year is not None and int(name.split("_")[-2]) != args.year:
            continue
        jobs.append((key, int(size)))
    if not jobs or args.workers < 1:
        parser.error("Select a matching file and a positive worker count")
    failures = 0
    with ThreadPoolExecutor(args.workers) as pool:
        tasks = {
            pool.submit(process, key, size, args.output): key for key, size in jobs
        }
        for n, task in enumerate(as_completed(tasks), 1):
            try:
                status = task.result()
            except Exception as exc:
                failures += 1
                status = f"failed ({exc})"
            print(f"[{n}/{len(tasks)}] {status} {tasks[task]}", flush=True)
    if failures:
        sys.exit(f"{failures} files failed. Rerun the same command to retry.")


if __name__ == "__main__":
    main()
