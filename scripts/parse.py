#!/usr/bin/env python3

import re
from pathlib import Path
from subprocess import run

script_dir = Path(__file__).resolve().parent
project_root = script_dir.parent
root = project_root / "gmsh"
log_dir = project_root / "parse_logs"

log_dir.mkdir(exist_ok=True)

files = sorted(p for p in root.rglob("*.geo") if p.is_file())

error_pattern = re.compile(r"\(ERROR(?:\s|\))")
missing_pattern = re.compile(r"\(MISSING(?:\s|\))")

total_errors = 0
total_missing = 0
failed_files = []

for idx, file in enumerate(files, start=1):
    rel = file.relative_to(project_root)

    result = run(
        [
            "tree-sitter",
            "parse",
            f"--grammar-path={project_root!s}",
            str(file),
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        check=False,
    )

    errors = len(error_pattern.findall(result.stdout))
    missing = len(missing_pattern.findall(result.stdout))

    total_errors += errors
    total_missing += missing

    if result.returncode != 0 or errors or missing:
        failed_files.append((rel, errors, missing, result.returncode))

        log_name = file.relative_to(root).as_posix().replace("/", "__") + ".log"
        (log_dir / log_name).write_text(result.stdout + "\n" + result.stderr)

    if idx == 1 or idx % 10 == 0 or idx == len(files):
        print(f"Processed {idx} / {len(files)}")

print()
print(f"Total files:       {len(files)}")
print(f"Files with errors: {len(failed_files)}")
print(f"ERROR nodes:       {total_errors}")
print(f"MISSING nodes:     {total_missing}")

print("\nTop 30 files:")
for rel, errors, missing, code in sorted(
    failed_files,
    key=lambda item: item[1] + item[2],
    reverse=True,
)[:30]:
    print(f"{rel}: ERROR={errors}, MISSING={missing}, exit={code}")
