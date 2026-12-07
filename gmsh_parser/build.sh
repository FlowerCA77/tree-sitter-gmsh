#!/bin/sh

set -eu

# ---------------------------------------------------------------------------
#  Resolve project directory
# ---------------------------------------------------------------------------

PROJECT_DIR=$(
    CDPATH="cd \"$(dirname "$0")\"" && pwd
)

BUILD_DIR="${PROJECT_DIR}/build"

printf "\nProject Directory: %b" "${PROJECT_DIR}"
printf "\nBuild Directory: %b\n\n" "${BUILD_DIR}"

# ---------------------------------------------------------------------------
#  Optional clean build
# ---------------------------------------------------------------------------

if [ "${1:-}" = "--clean" ]; then
    rm -rf "${BUILD_DIR}"
fi

mkdir -p "${BUILD_DIR}"

# ---------------------------------------------------------------------------
#  Configure
# ---------------------------------------------------------------------------

cmake \
    -S "${PROJECT_DIR}" \
    -B "${BUILD_DIR}" \
    -G Ninja \
    --graphviz="${BUILD_DIR}/cmake-targets.dot" \
    -DCMAKE_EXPORT_COMPILE_COMMANDS=ON

# ---------------------------------------------------------------------------
#  Build
# ---------------------------------------------------------------------------

cmake --build "${BUILD_DIR}" --parallel

# ---------------------------------------------------------------------------
#  Export Ninja build graph
# ---------------------------------------------------------------------------

ninja -C "${BUILD_DIR}" -t graph all \
    >"${BUILD_DIR}/ninja-graph.dot"

# ---------------------------------------------------------------------------
#  Render graphs
# ---------------------------------------------------------------------------

find "$BUILD_DIR" -type f -name '*.dot' -exec sh -c '
    for dotfile do
        dot -Tpng "$dotfile" -o "${dotfile%.dot}.png"
    done
' sh {} +

printf '\nBuild completed successfully.\n'
