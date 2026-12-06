from pathlib import Path

import lief
from rich.console import Console
from rich.table import Table
from typer import Typer

console = Console()

inspect_app = Typer(
    name="inspect",
    help="Inspect a binary file.",
    no_args_is_help=True,
)


@inspect_app.command(name="macho", no_args_is_help=True)
def inspect(fp: Path):
    """
    Inspect a Mach-O binary file.
    """
    binary = lief.MachO.parse(fp)
    assert binary is not None

    for macho in binary:
        console.print(macho.header)

        fields = {
            "Symbol": "name",
            "Demangled": "demangled_name",
            "Type": "type",
            "Raw Type": "raw_type",
            "Value": "value",
            "Category": "category",
            "Origin": "origin",
            "Section index": "numberof_sections",
            "Description": "description",
        }

        table = Table(*fields.keys())

        for symbol in macho.symbols:
            table.add_row(*(str(symbol.__getattribute__(field)) for field in fields.values()))

        console.print(table)
