#!/usr/bin/env python3

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_ITERATIONS = 300
MARKER = "/* AUTO_CONFLICTS */"
REPORTS_FILE = Path(__file__).resolve().parent / "build" / "conflict_reports.jsonl"


def find_conflict(node):
    """Find the first BuildTables Conflict object in JSON summary."""
    if isinstance(node, dict):
        if "possible_interpretations" in node:
            return node

        for value in node.values():
            result = find_conflict(value)
            if result is not None:
                return result

    elif isinstance(node, list):
        for value in node:
            result = find_conflict(value)
            if result is not None:
                return result

    return None


def parse_summary(output):
    """Parse JSON even if the CLI adds text around it."""
    start = output.find("{")
    end = output.rfind("}")

    if start < 0 or end < start:
        return None

    try:
        return json.loads(output[start : end + 1])
    except json.JSONDecodeError:
        return None


def make_conflict(interpretations):
    names = [item.get("variable_name") for item in interpretations if item.get("variable_name")]

    if len(names) < 2:
        return None

    visited = set()
    unique = []

    for name in names:
        if name not in visited:
            visited.add(name)
            unique.append(name)

    return tuple(unique)


def conflict_key(conflict):
    return tuple(sorted(conflict))


def main():
    cli = ROOT / "node_modules" / ".bin" / "tree-sitter"

    if not cli.exists():
        raise RuntimeError("Cannot find node_modules/.bin/tree-sitter")

    ambiguity_path = ROOT / "grammar" / "ambiguity.ts"
    original_ambiguity = ambiguity_path.read_text()

    if MARKER not in original_ambiguity:
        raise RuntimeError(f"Missing marker in {ambiguity_path}")

    # Only the files needed to evaluate grammar.js.
    with tempfile.TemporaryDirectory(prefix="gmsh-conflicts-") as temp:
        work = Path(temp)

        shutil.copy2(ROOT / "grammar.js", work / "grammar.js")
        shutil.copy2(ROOT / "tree-sitter.json", work / "tree-sitter.json")
        shutil.copytree(ROOT / "grammar", work / "grammar")
        shutil.copytree(ROOT / "assets", work / "assets")

        # Reuse the installed CLI and dependencies.
        (work / "node_modules").symlink_to(ROOT / "node_modules", target_is_directory=True)

        temp_ambiguity = work / "grammar" / "ambiguity.ts"
        base_ambiguity = temp_ambiguity.read_text()

        conflicts = []
        seen = set()
        reports = []

        for iteration in range(1, MAX_ITERATIONS + 1):
            generated = "\n".join(
                "        [" + ", ".join(f"$.{name}" for name in conflict) + "]," for conflict in conflicts
            )

            temp_ambiguity.write_text(base_ambiguity.replace(MARKER, generated))

            result = subprocess.run(
                [str(cli), "generate", "--json-summary"], check=False, cwd=work, capture_output=True, text=True
            )

            if result.returncode == 0:
                print(f"\nGeneration succeeded after {iteration - 1} conflicts.")
                break

            summary = parse_summary(result.stdout + "\n" + result.stderr)

            if summary is None:
                print("\nCannot parse JSON summary.")
                print(result.stdout)
                print(result.stderr)
                break

            conflict_data = find_conflict(summary)

            if conflict_data is None:
                print("\nNo unresolved BuildTables Conflict found.")
                print(json.dumps(summary, indent=2))
                break

            interpretations = conflict_data["possible_interpretations"]
            candidate = make_conflict(interpretations)

            report = {
                "iteration": iteration,
                "symbol_sequence": conflict_data.get("symbol_sequence"),
                "conflicting_lookahead": conflict_data.get("conflicting_lookahead"),
                "possible_interpretations": interpretations,
                "possible_resolutions": conflict_data.get("possible_resolutions"),
                "candidate_conflict": candidate,
            }

            reports.append(report)

            print(f"\n[{iteration}]")
            print("Sequence:", report["symbol_sequence"])
            print("Lookahead:", report["conflicting_lookahead"])
            print("Interpretations:", [item.get("variable_name") for item in interpretations])
            print("Resolutions:", report["possible_resolutions"])

            if candidate is None:
                print("Cannot construct a conflict declaration.")
                break

            key = conflict_key(candidate)

            if key in seen:
                print("Conflict already declared; stopping to avoid a loop.")
                break

            seen.add(key)
            conflicts.append(candidate)

        else:
            print(f"\nStopped after {MAX_ITERATIONS} iterations.")

        print("\n========== SUMMARY ==========")
        print(f"Collected conflicts: {len(conflicts)}")
        REPORTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with REPORTS_FILE.open("w", encoding="utf-8") as output:
            for report in reports:
                output.write(json.dumps(report, ensure_ascii=False) + "\n")

        print("\nSuggested declarations:")
        for conflict in conflicts:
            print(f"[{', '.join([f'$.{name}' for name in conflict])}],")


if __name__ == "__main__":
    raise SystemExit(main())
