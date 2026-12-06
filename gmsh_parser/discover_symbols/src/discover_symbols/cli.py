import lief
from rich.console import Console
from typer import Typer

from .subcli.inspect import inspect_app

console = Console()

app = Typer(
    name="discover-symbols",
    help="Analyze object-file symbol dependencies.",
    no_args_is_help=True,
)


@app.callback()
def callback():
    pass


@app.command(name="version")
def version():
    console.print("LIEF Version:", lief.__version__)  # ty: ignore[missing-attribute]
    console.print("LIEF Extended:", lief._lief.__extended__)  # ty: ignore[missing-attribute]


app.add_typer(inspect_app)
