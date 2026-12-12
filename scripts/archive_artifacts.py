#!/usr/bin/env python3

import io
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path(__file__).resolve().parent / "archive.tar.gz"

REQUIRED = [
    "scripts/build",
    "scripts/check_builtins.py",
    "scripts/collect_conflicts.py",
    "grammar",
    "grammar.js",
    "tree-sitter.json",
    "src/grammar.json",
    "src/parser.c",
    "src/node-types.json",
    "gmsh/src/parser/Gmsh.y",
    "gmsh/src/parser/Gmsh.l",
    "gmsh/src/parser/Gmsh.yy.cpp",
    "gmsh/src/parser/Gmsh.tab.cpp",
    "gmsh/src/parser/Gmsh.tab.hpp",
]

OPTIONAL = ["gmsh/examples", "tutorials", "benchmarks"]


def git_commit(path: Path) -> str:
    return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()


def fetch_artifacts() -> list[Path]:
    artifacts = []

    for relative in REQUIRED:
        path = ROOT / relative

        if not path.exists():
            raise FileNotFoundError(path)

        artifacts.append(path)

    for relative in OPTIONAL:
        path = ROOT / relative

        if path.exists():
            artifacts.append(path)

    return artifacts


def make_manifest(artifacts: list[Path]) -> bytes:
    lines = [
        "Archive manifest",
        "================",
        "",
        f"Repository commit: {git_commit(ROOT)}",
        f"Gmsh submodule commit: {git_commit(ROOT / 'gmsh')}",
        "",
        "Included artifacts:",
    ]

    for artifact in artifacts:
        relative = artifact.relative_to(ROOT)
        lines.append(f"  {relative}")

    lines.append("")
    return "\n".join(lines).encode("utf-8")


def main():
    artifacts = fetch_artifacts()

    with tarfile.open(ARCHIVE, "w:gz") as tar:
        for artifact in artifacts:
            tar.add(artifact, arcname=Path("artifacts") / artifact.relative_to(ROOT))

        manifest = make_manifest(artifacts)

        info = tarfile.TarInfo("artifacts/manifest.txt")
        info.size = len(manifest)

        tar.addfile(info, io.BytesIO(manifest))


if __name__ == "__main__":
    raise SystemExit(main())
