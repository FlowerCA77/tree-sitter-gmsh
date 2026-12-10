#!/usr/bin/env bash
set -euo pipefail

mkdir -p ./assets

makeinfo --xml \
    -o ./assets/gmsh.xml \
    ./gmsh/doc/texinfo/gmsh.texi

uv run --no-project --with lxml \
    python ./scripts/parse_manual/main.py \
    --xml ./assets/gmsh.xml \
    --output ./assets/manual-source.json
