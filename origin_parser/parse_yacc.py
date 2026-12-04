#!/usr/bin/python3

from os import chdir
from os.path import dirname
from sys import stderr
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
        print(f"[WARNING] unknown symbols = {unknown_symbols}", file=stderr)
        print(f"[WARNING] useless rukes = {useless_rules}", file=stderr)
        print(f"[WARNING] invalid lhs = {invalid_lhs}", file=stderr)

    return productions, terminal_table, nonterminal_table


if __name__ == "__main__":
    chdir(dirname(__file__))

    tree = ET.parse("./assets/Gmsh.xml")
    root = tree.getroot()

    if (grammar := root.find("grammar")) is not None:
        if (rules := grammar.find("rules")) is not None:
            if (terminals := grammar.find("terminals")) is not None:
                if (nonterminals := grammar.find("nonterminals")) is not None:
                    parse_parser(rules, terminals, nonterminals)
                else:
                    raise ValueError("Cannot identify <nonterminals /> in <grammar />")
            else:
                raise ValueError("Cannot identify <terminals /> in <grammar />")
        else:
            raise ValueError("Cannot identify <rules /> in <grammar />")
    else:
        raise ValueError("Cannot identify <grammar /> in Gmsh.xml")
