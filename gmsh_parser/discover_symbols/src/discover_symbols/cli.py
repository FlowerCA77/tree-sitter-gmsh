from typer import Typer

app = Typer(
    name="discover-symbols",
    help="Analyze object-file symbol dependencies.",
)

##################
### Somke test ###
### TEMP CODE  ###
##################   START HERE

# ruff: noqa
# fmt: off

import lief
from pathlib import Path


@app.command()
def lief_smoketest(fp: Path):
    binary = lief.MachO.parse(fp)
    assert binary is not None

    for macho in binary:
        print(macho.header.file_type)

        for symbol in macho.symbols:
            print(
                symbol.name,                ",",
                symbol.demangled_name,      ",",
                symbol.type,                ",",
                symbol.category,            ",",
                symbol.origin,              ",",
                symbol.is_external,         ",",
                symbol.description,         ",",
            )


# fmt: on
# ruff: noqa: enable=all

##################   END HERE
