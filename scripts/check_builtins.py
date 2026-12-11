#!/usr/bin/env python3

import json
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from subprocess import run

# ==================================================
# Configuration
# ==================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GMSH_ROOT = PROJECT_ROOT / "gmsh"

OUTPUT_DIR = Path(__file__).resolve().parent / "build"
ERROR_DIR = OUTPUT_DIR / "errors"
RESULT_FILE = OUTPUT_DIR / "results.jsonl"

MAX_WORKERS = 16
PROGRESS_INTERVAL = 10

ERROR_PATTERN = re.compile(r"\(ERROR(?:\s|\))")
MISSING_PATTERN = re.compile(r"\(MISSING(?:\s|\))")

ERROR_SPAN_PATTERN = re.compile(
    r"\(ERROR\s+\[(\d+),\s*(\d+)\]"
    r"\s*-\s*\[(\d+),\s*(\d+)\]"
)

# ==================================================
# Parse
# ==================================================


def parse_one(file: Path) -> dict:
    relative_path = file.relative_to(GMSH_ROOT)

    start = time.perf_counter()

    try:
        result = run(
            [
                "tree-sitter",
                "parse",
                "--grammar-path",
                str(PROJECT_ROOT),
                str(file),
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    except OSError as error:
        return {
            "file": relative_path.as_posix(),
            "status": "launch_error",
            "returncode": None,
            "errors": 0,
            "missing": 0,
            "first_error": None,
            "elapsed": time.perf_counter() - start,
            "message": str(error),
        }

    elapsed = time.perf_counter() - start

    errors = len(ERROR_PATTERN.findall(result.stdout))
    missing = len(MISSING_PATTERN.findall(result.stdout))

    first_error = ERROR_SPAN_PATTERN.search(result.stdout)

    if first_error:
        first_error = {
            "start": [
                int(first_error.group(1)),
                int(first_error.group(2)),
            ],
            "end": [
                int(first_error.group(3)),
                int(first_error.group(4)),
            ],
        }

    if errors or missing:
        status = "parse_error"
    elif result.returncode != 0:
        status = "cli_error"
    else:
        status = "ok"

    record = {
        "file": relative_path.as_posix(),
        "status": status,
        "returncode": result.returncode,
        "errors": errors,
        "missing": missing,
        "first_error": first_error,
        "elapsed": round(elapsed, 4),
    }

    # Save complete output only for unsuccessful parses.
    if status != "ok":
        log_file = (ERROR_DIR / relative_path).with_suffix(".log")
        log_file.parent.mkdir(parents=True, exist_ok=True)

        log_file.write_text(
            result.stdout + "\n" + result.stderr,
            encoding="utf-8",
        )

        record["log"] = log_file.relative_to(OUTPUT_DIR).as_posix()

    return record


# ==================================================
# Main
# ==================================================


def main() -> None:
    files = sorted(file for file in GMSH_ROOT.rglob("*.geo") if file.is_file())

    if not files:
        raise RuntimeError(f"No .geo files found in {GMSH_ROOT}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Remove logs from the previous run.
    if ERROR_DIR.exists():
        shutil.rmtree(ERROR_DIR)

    ERROR_DIR.mkdir(parents=True)

    results = []

    start = time.perf_counter()

    print(f"Total files: {len(files)}")
    print(f"Workers:     {MAX_WORKERS}")
    print()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(parse_one, file): file for file in files}

        for completed, future in enumerate(
            as_completed(futures),
            start=1,
        ):
            result = future.result()
            results.append(result)

            if completed == 1 or completed % PROGRESS_INTERVAL == 0 or completed == len(files):
                print(
                    f"Processed {completed} / {len(files)}",
                    flush=True,
                )

    # Stable ordering.
    results.sort(key=lambda result: result["file"])

    # Write JSONL.
    with RESULT_FILE.open("w", encoding="utf-8") as output:
        for result in results:
            output.write(json.dumps(result, ensure_ascii=False) + "\n")

    # ==================================================
    # Summary
    # ==================================================

    total_errors = sum(r["errors"] for r in results)
    total_missing = sum(r["missing"] for r in results)

    files_with_errors = sum(r["status"] == "parse_error" for r in results)

    cli_failures = sum(r["status"] in ("cli_error", "launch_error") for r in results)

    successful = sum(r["status"] == "ok" for r in results)

    elapsed = time.perf_counter() - start

    print()
    print(f"Total files:       {len(results)}")
    print(f"Successful:        {successful}")
    print(f"Files with errors: {files_with_errors}")
    print(f"CLI failures:      {cli_failures}")
    print(f"ERROR nodes:       {total_errors}")
    print(f"MISSING nodes:     {total_missing}")
    print(f"Elapsed:           {elapsed:.2f} s")
    print(f"Throughput:        {len(results) / elapsed:.2f} files/s")

    # ==================================================
    # Top 30
    # ==================================================

    failed = sorted(
        (r for r in results if r["status"] != "ok"),
        key=lambda r: r["errors"] + r["missing"],
        reverse=True,
    )

    print()
    print("Top 30 files:")

    for result in failed[:30]:
        print(f"{result['file']}: ERROR={result['errors']}, MISSING={result['missing']}, status={result['status']}")


if __name__ == "__main__":
    main()
