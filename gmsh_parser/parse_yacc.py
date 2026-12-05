#!/usr/bin/python3

from argparse import ArgumentParser
from json import dump as jsondump
from pathlib import Path
from warnings import warn
from xml.etree import ElementTree as ET


def parse_rules(rules: ET.Element) -> list:
    productions = []

    for rule in rules.findall("rule"):
        lhs = rule.findtext("lhs")
        rhs = [symbol.text for symbol in rule.findall("./rhs/symbol")]

        if (number := rule.get("number")) is not None:
            productions.append(
                {
                    "number": int(number),
                    "lhs": lhs,
                    "rhs": rhs,
                    "usefulness": rule.get("usefulness"),
                }
            )
        else:
            ET.indent(rule)
            raise ValueError(f"Found unnumbered rules: \n{ET.tostring(rule, encoding='unicode')}")

    return productions


def parse_terminals(terminals: ET.Element) -> dict:
    terminal_table = {}

    for terminal in terminals.findall("terminal"):
        name = terminal.get("name")
        symbol_number = terminal.get("symbol-number")
        token_number = terminal.get("token-number")
        prec = terminal.get("prec")

        if symbol_number is not None and token_number is not None:
            terminal_table[name] = {
                "symbol_number": int(symbol_number),
                "token_number": int(token_number),
                "precedence": int(prec) if prec is not None else None,
                "associativity": terminal.get("assoc"),
                "usefulness": terminal.get("usefulness"),
            }

    return terminal_table


def parse_nonterminals(nonterminals: ET.Element) -> dict:
    nonterminal_table = {}

    for nonterminal in nonterminals.findall("nonterminal"):
        name = nonterminal.get("name")
        symbol_number = nonterminal.get("symbol-number")

        if symbol_number is not None:
            nonterminal_table[name] = {
                "symbol_number": int(symbol_number),
                "type": nonterminal.get("type"),
                "usefulness": nonterminal.get("usefulness"),
            }

    return nonterminal_table


def parse_parser(rules: ET.Element, terminals: ET.Element, nonterminals: ET.Element) -> tuple[list, dict, dict]:
    productions = parse_rules(rules)
    terminal_table = parse_terminals(terminals)
    nonterminal_table = parse_nonterminals(nonterminals)

    known_symbols = set(terminal_table) | set(nonterminal_table)

    unknown_symbols = {
        symbol for production in productions for symbol in production["rhs"] if symbol not in known_symbols
    }

    useless_rules = [production for production in productions if production["usefulness"] != "useful"]

    invalid_lhs = {production["lhs"] for production in productions if production["lhs"] not in nonterminal_table}

    if len(unknown_symbols) != 0 or len(useless_rules) != 0 or len(invalid_lhs) != 0:
        warn(f"unknown symbols = {unknown_symbols}")
        warn(f"useless rukes = {useless_rules}")
        warn(f"invalid lhs = {invalid_lhs}")

    return productions, terminal_table, nonterminal_table


def main():
    parser = ArgumentParser(description="Extract Gmsh parser grammar from Bison XML.")

    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="Input Bison XML file",
    )

    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output parser JSON file",
    )

    args = parser.parse_args()

    tree = ET.parse(args.input)
    root = tree.getroot()

    grammar = root.find("grammar")
    if grammar is None:
        raise ValueError("Cannot identify <grammar /> in Bison XML")

    rules = grammar.find("rules")
    terminals = grammar.find("terminals")
    nonterminals = grammar.find("nonterminals")

    if rules is None:
        raise ValueError("Cannot identify <rules /> in <grammar />")

    if terminals is None:
        raise ValueError("Cannot identify <terminals /> in <grammar />")

    if nonterminals is None:
        raise ValueError("Cannot identify <nonterminals /> in <grammar />")

    productions, terminal_table, nonterminal_table = parse_parser(
        rules,
        terminals,
        nonterminals,
    )

    output = {
        "productions": productions,
        "terminals": terminal_table,
        "nonterminals": nonterminal_table,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)

    with args.output.open("w", encoding="utf-8") as f:
        jsondump(output, f, ensure_ascii=False, indent=4)
        f.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())
