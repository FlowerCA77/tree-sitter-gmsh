#!/usr/bin/env python3

import argparse
import csv
import json
import re
import subprocess
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

DEFINED_TYPES = set("TtWwDdBbSsGgVv")
UNDEFINED_TYPES = set("Uu")


def run_nm(nm: str, object_file: Path) -> list[str]:
    """
    run
    ```
    nm -g object_file
    ```
    """
    result = subprocess.run(
        [nm, "-g", str(object_file)],
        check=True,
        capture_output=True,
        text=True,
    )

    return result.stdout.splitlines()


def parse_nm_line(line: str) -> dict[str, str] | None:
    """
    Typical output:

    0000000000000000 T _gmsh_yylex
                     U _gmsh_yylval
    """

    match = re.match(
        r"^\s*(?:(?P<address>[0-9a-fA-F]+)\s+)?"
        r"(?P<type>[A-Za-z?])\s+"
        r"(?P<symbol>\S+)\s*$",
        line,
    )

    if not match:
        return None

    return {
        "address": match.group("address") or "",
        "type": match.group("type"),
        "symbol": match.group("symbol"),
    }


def load_object_sources(path: Path) -> dict[Path, Path]:
    """
    compile_commands.json scheme:
    ```json
    [
        {
            "directory": path str,
            "command": command str,
            "file": path str,
            "output": path str
        },
        ...
    ]
    ```

    returns `dict[Path, Path]` mapping from object file to source file
    ```
    Path(object_file.resolve()) --> Path(source_file.resolve())
    ```

    CMake Example
    ```json
    [
        {
            "directory": "/home/alice/foo/build",
            "command": "/usr/bin/c++ -I/home/alice/foo/include -o CMakeFiles/hello.dir/src/hello.o -c /home/alice/foo/src/hello.cpp",
            "file": "/home/alice/foo/src/hello.cpp",
            "output": "/home/alice/foo/build/CMakeFiles/hello.dir/src/hello.o"
        },
        {
            "directory": "/home/alice/foo/build",
            "command": "/usr/bin/c++ -I/home/alice/foo/include -o CMakeFiles/hello.dir/src/world.o -c /home/alice/foo/src/world.cpp",
            "file": "/home/alice/foo/src/world.cpp",
            "output": "/home/alice/foo/build/CMakeFiles/hello.dir/src/world.o"
        },
    ]
    ```
    gives
    ```
    {
        Path("/home/alice/foo/build/CMakeFiles/hello.dir/src/hello.o"): Path("/home/alice/foo/src/hello.cpp")
        Path("/home/alice/foo/build/CMakeFiles/hello.dir/src/world.o"): Path("/home/alice/foo/src/world.cpp")
    }
    ```

    Makefile Example
    ```json
    [
        {
            "directory": "/home/alice/foo",
            "command": "/usr/bin/c++ -I./include -o hello.o -c ./hello.cpp",
            "file": "./hello.cpp",
            "output": "./hello.o"
        },
        {
            "directory": "/home/alice/foo",
            "command": "/usr/bin/c++ -I./include -o world.o -c ./world.cpp",
            "file": "./world.cpp",
            "output": "./world.o"
        },
    ]
    ```
    gives
    ```
    {
        Path("/home/alice/foo/hello.o"): Path("/home/alice/foo/hello.cpp")
        Path("/home/alice/foo/world.o"): Path("/home/alice/foo/world.cpp")
    }
    ```
    """
    with path.open(encoding="utf-8") as f:
        commands: list[dict[str, str]] = json.load(f)

    result = {}

    for entry in commands:
        if "output" not in entry:
            continue

        directory = Path(entry["directory"])

        object_file = Path(entry["output"])
        if not object_file.is_absolute():
            object_file = directory / object_file

        source_file = Path(entry["file"])
        if not source_file.is_absolute():
            source_file = directory / source_file

        result[object_file.resolve()] = source_file.resolve()

    return result


def collect_definitions(nm: str, object_files: list[Path]) -> dict[str, list[dict[str, str | Path]]]:
    """
    Returns `dict[str, list[dict[str, str | Path]]]`, scheme:
    ```
    {
        (symbol["symbol"]: str): [
            {
                "symbol_type": (symbol["type"]: str),
                "address": (symbol["address"]: str),
                "object_file": (object_file: Path)
            },
            ...
        ],
        ...
    }
    ```

    Example: `collect_undefined("nm", [Path("hello.o")])`, if `nm -g hello.o` generate output
    ```
    0000000000000000 T _gmsh_yylex
                     U _gmsh_yylval
    ```
    then
    ```
    {
        "_gmsh_yylex": [{
            "symbol_type": "T",
            "address": "0000000000000000",
            "object_file": Path("hello.o")
        }],
        "_gmsh_yylval": [{
            "symbol_type": "U",
            "address": "",
            "object_file": Path("hello.o")
        }]
    }
    ```
    """
    definitions: dict[str, list[dict[str, str | Path]]] = defaultdict(list)

    for object_file in object_files:
        for line in run_nm(nm, object_file):
            symbol = parse_nm_line(line)

            if symbol is None:
                continue

            if symbol["type"] not in DEFINED_TYPES:
                continue

            definitions[symbol["symbol"]].append(
                {
                    "symbol_type": symbol["type"],
                    "address": symbol["address"],
                    "object_file": object_file,
                }
            )

    return definitions


def collect_undefined(nm: str, scanner_object: Path) -> list[str]:
    result = []

    for line in run_nm(nm, scanner_object):
        symbol = parse_nm_line(line)

        if symbol is None:
            continue

        if symbol["type"] not in UNDEFINED_TYPES:
            continue

        result.append(symbol["symbol"])

    return result


def demangle_symbols(symbols: Iterable[str], cxxfilt: str) -> dict[str, str]:
    """
    Demangle symbols in one c++filt invocation.

    Mach-O adds an extra leading underscore to C++ symbols.
    For example:

        __Z10gmsh_yylexv -> _Z10gmsh_yylexv
    """

    symbols = list(dict.fromkeys(symbols))

    if not symbols:
        return {}

    inputs = [symbol[1:] if symbol.startswith("__Z") else symbol for symbol in symbols]

    result = subprocess.run(
        [cxxfilt],
        input="\n".join(inputs) + "\n",
        check=True,
        capture_output=True,
        text=True,
    )

    outputs = result.stdout.splitlines()

    if len(outputs) != len(symbols):
        raise RuntimeError(
            f"c++filt returned an unexpected number of lines: expected {len(symbols)}, got {len(outputs)}"
        )

    return dict(zip(symbols, outputs))


def main():
    parser = argparse.ArgumentParser(description="Discover Gmsh object-file symbol dependencies.")

    parser.add_argument(
        "--nm",
        default="nm",
        help="nm executable",
    )

    parser.add_argument(
        "--cxxfilt",
        default="c++filt",
        help="C++ symbol demangler executable",
    )

    parser.add_argument(
        "--compile-commands",
        type=Path,
        required=True,
        help="Path to compile_commands.json",
    )

    parser.add_argument(
        "--scanner-object",
        type=Path,
        required=True,
        help="Path to Gmsh.yy.cpp.o",
    )

    parser.add_argument(
        "--object-dir",
        type=Path,
        required=True,
        help="Directory containing Gmsh object files",
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output CSV path",
    )

    args = parser.parse_args()

    object_sources = load_object_sources(args.compile_commands)

    scanner_object: Path = args.scanner_object.resolve()
    object_dir: Path = args.object_dir.resolve()

    # 1. Collect undefined symbols from the scanner.
    undefined = collect_undefined(args.nm, scanner_object)

    # 2. Find all candidate object files.
    object_files = sorted(p.resolve() for p in object_dir.rglob("*.o") if p.resolve() != scanner_object)

    # 3. Collect definitions from candidate object files.
    definitions = collect_definitions(args.nm, object_files)

    # 4. Demangle all relevant symbols in one invocation.
    all_symbols = set(undefined)
    all_symbols.update(definitions.keys())

    demangled = demangle_symbols(all_symbols, args.cxxfilt)

    # 5. Write the symbol report.
    args.output.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "demangled_symbol",
        "raw_symbol",
        "symbol_type",
        "address",
        "object_file",
        "source_file",
        "resolution",
    ]

    with args.output.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for raw_symbol in undefined:
            matches = definitions.get(raw_symbol, [])

            if not matches:
                writer.writerow(
                    {
                        "demangled_symbol": demangled.get(raw_symbol, ""),
                        "raw_symbol": raw_symbol,
                        "symbol_type": "",
                        "address": "",
                        "object_file": "",
                        "source_file": "",
                        "resolution": "external",
                    }
                )
                continue

            resolution = "resolved" if len(matches) == 1 else "ambiguous"

            for match in matches:
                object_file = match["object_file"]

                writer.writerow(
                    {
                        "demangled_symbol": demangled.get(raw_symbol, ""),
                        "raw_symbol": raw_symbol,
                        "symbol_type": match["symbol_type"],
                        "address": match["address"],
                        "object_file": str(object_file),
                        "source_file": str(object_sources.get(object_file, "")),
                        "resolution": resolution,
                    }
                )


if __name__ == "__main__":
    raise SystemExit(main())
