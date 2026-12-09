from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from lxml import etree  # ty: ignore[import-not-found]

CHAPTER_TITLE = "Gmsh scripting language"
SECTION_TAGS = {"section", "subsection", "subsubsection"}

# Each item is a semantic definition in the order used by the manual.
# "production" means a Texinfo example; "named-table" means a
# metasyntactic variable followed by an ftable; "table" means a
# section containing exactly one ftable.
# The manual uses these XML entities in syntax examples.
ENTITY_LITERALS = {
    "lbrace": "{",
    "rbrace": "}",
    "dots": "...",
    "lt": "<",
    "gt": ">",
    "amp": "&",
}

TOKEN_RE = re.compile(
    r"\s+"
    r"|\.\.\."
    r"|[A-Za-z_][A-Za-z_0-9]*"
    r"|(?:\+=|-=|\*=|/=|==|!=|&&|\|\||::)"
    r"|.",
    re.DOTALL,
)
OPERATOR_TOKEN_RE = re.compile(
    r"\s+|(?:<=|>=|==|!=|&&|\|\||\+=|-=|\*=|/=)|.",
    re.DOTALL,
)


def tag(node: etree._Element) -> str | None:
    return etree.QName(node).localname if isinstance(node.tag, str) else None


def node_text(node: etree._Element) -> str:
    if not isinstance(node.tag, str):
        return ""
    return "".join(node.itertext()).strip()


def direct_title(node: etree._Element) -> str:
    return next(
        (node_text(child) for child in node if tag(child) == "sectiontitle"),
        "",
    )


def load_xml(path: Path) -> etree._Element:
    if not path.is_file():
        raise FileNotFoundError(path)

    # Keep user-defined Texinfo entities unresolved. The grammar parser
    # maps only the three entities that occur in the syntax notation.
    parser = etree.XMLParser(
        load_dtd=False,
        resolve_entities=False,
        no_network=True,
        remove_comments=True,
    )
    return etree.parse(str(path), parser).getroot()


def find_chapter(root: etree._Element) -> etree._Element:
    matches = [node for node in root.iter() if tag(node) == "chapter" and direct_title(node) == CHAPTER_TITLE]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one chapter {CHAPTER_TITLE!r}; found {len(matches)}")
    return matches[0]


def find_section(parent: etree._Element, title: str) -> etree._Element:
    matches = [child for child in parent if tag(child) in SECTION_TAGS and direct_title(child) == title]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one section {title!r}; found {len(matches)}")
    return matches[0]


def section_at(chapter: etree._Element, path: list[str]) -> etree._Element:
    current = chapter
    for title in path:
        current = find_section(current, title)
    return current


def tokenize_text(
    value: str,
    operator_mode: bool = False,
) -> list[tuple[str, str]]:
    result = []
    token_re = OPERATOR_TOKEN_RE if operator_mode else TOKEN_RE
    for match in token_re.finditer(value):
        token = match.group()
        if token.isspace():
            continue
        if token == "...":
            result.append(("repeat", token))
        elif token == "|" and not operator_mode or re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", token):
            result.append(("literal", token))
        else:
            result.append(("literal", token))
    return result


def xml_tokens(
    node: etree._Element,
    operator_mode: bool = False,
) -> list[tuple[str, str]]:
    """Read syntax-bearing mixed content as a stream of grammar tokens."""
    tokens: list[tuple[str, str]] = []

    def visit(element: etree._Element) -> None:
        if element.text:
            tokens.extend(tokenize_text(element.text, operator_mode))

        for child in element:
            child_tag = tag(child)

            if isinstance(child, etree._Entity):
                literal = ENTITY_LITERALS.get(child.name)
                if literal is None:
                    raise ValueError(f"Unexpected Texinfo entity &{child.name}; in syntax")
                if literal == "...":
                    tokens.append(("repeat", literal))
                else:
                    tokens.append(("literal", literal))

            elif child_tag == "var":
                tokens.append(("reference", node_text(child)))

            elif child_tag == "indexterm":
                # Index entries are metadata, not visible grammar syntax.
                pass

            elif child_tag is not None:
                visit(child)

            if child.tail:
                tokens.extend(tokenize_text(child.tail, operator_mode))

    visit(node)
    return tokens


def simplify_sequence(items: list[dict[str, Any]]) -> dict[str, Any]:
    flattened = []
    for item in items:
        if item.get("type") == "sequence":
            flattened.extend(item["items"])
        else:
            flattened.append(item)

    if len(flattened) == 1:
        return flattened[0]
    return {"type": "sequence", "items": flattened}


class EBNFParser:
    """Parser for the Gmsh Manual's compact, non-standard EBNF notation.

    The Manual does not use a globally consistent precedence for `|`. Each
    production therefore supplies the exact pipe occurrences that are inline
    alternatives. Parenthesized/braced/bracketed groups are parsed recursively.
    """

    CLOSERS = {"(": ")", "{": "}", "[": "]"}  # noqa: RUF012

    def __init__(self, tokens, source, angle_optional=True, inline_pipe_occurrences=(), expected_pipe_count=None):
        self.tokens = list(tokens)
        self.source = source
        self.angle_optional = angle_optional
        self.pos = 0
        self.inline_pipe_occurrences = set(inline_pipe_occurrences)
        pipe_count = sum(token == ("literal", "|") for token in self.tokens)
        if expected_pipe_count is not None and pipe_count != expected_pipe_count:
            raise ValueError(
                f"{self.source}: expected {expected_pipe_count} pipe tokens, "
                f"found {pipe_count}; review the per-rule pipe configuration"
            )
        invalid = self.inline_pipe_occurrences - set(range(pipe_count))
        if invalid:
            raise ValueError(
                f"{self.source}: inline pipe configuration refers to missing "
                f"occurrences {sorted(invalid)} (found {pipe_count})"
            )
        self.pipe_number = 0
        for i, token in enumerate(self.tokens):
            if token == ("literal", "|"):
                kind = "inline_pipe" if self.pipe_number in self.inline_pipe_occurrences else "literal"
                self.tokens[i] = (kind, "|")
                self.pipe_number += 1

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self):
        token = self.peek()
        if token is None:
            raise ValueError(f"{self.source}: unexpected end of syntax")
        self.pos += 1
        return token

    def parse(self):
        expression = self.parse_choice(stop_at=None)
        if self.peek() is not None:
            raise ValueError(
                f"{self.source}: unconsumed token {self.peek()!r} at position {self.pos}; "
                f"remaining={self.tokens[self.pos : self.pos + 12]!r}"
            )
        return expression

    def parse_choice(self, stop_at=None):
        alternatives = [self.parse_sequence(stop_at)]
        while self.peek() == ("literal", "|"):
            self.take()
            alternatives.append(self.parse_sequence(stop_at))
        if len(alternatives) == 1:
            return alternatives[0]
        return {"type": "choice", "alternatives": alternatives}

    def parse_atom(self, stop_at=None):
        token = self.peek()
        if token is None:
            raise ValueError(f"{self.source}: unexpected end of syntax")
        kind, value = token

        if value == "<" and self.angle_optional:
            self.take()
            content = self.parse_choice(stop_at=">")
            if self.peek() != ("literal", ">"):
                raise ValueError(f"{self.source}: optional group '<' has no matching '>'")
            self.take()
            # In forms such as `<, string-expression ...>`, the ellipsis
            # denotes a comma-separated repetition of the item, not an
            # optional comma followed by a repetition without separators.
            if (
                content.get("type") == "sequence"
                and len(content.get("items", [])) == 2
                and content["items"][0] == {"type": "literal", "value": ","}
                and content["items"][1].get("type") == "repeat"
            ):
                return {
                    "type": "repeat",
                    "content": simplify_sequence([content["items"][0], content["items"][1]["content"]]),
                }
            return {"type": "optional", "content": content}

        if value in self.CLOSERS:
            self.take()
            close = self.CLOSERS[value]
            if self.peek() == ("literal", close):
                self.take()
                return simplify_sequence(
                    [
                        {"type": "literal", "value": value},
                        {"type": "literal", "value": close},
                    ]
                )
            inner = self.parse_choice(stop_at=close)
            if self.peek() != ("literal", close):
                raise ValueError(f"{self.source}: opening {value!r} has no matching {close!r}")
            self.take()
            return simplify_sequence(
                [
                    {"type": "literal", "value": value},
                    inner,
                    {"type": "literal", "value": close},
                ]
            )

        if kind == "reference":
            self.take()
            return {"type": "reference", "name": value}
        if kind in {"repeat", "inline_pipe"}:
            raise ValueError(f"{self.source}: unexpected {kind} token {value!r}")
        self.take()
        return {"type": "literal", "value": value}

    def parse_sequence(self, stop_at=None):
        items = []
        while (token := self.peek()) is not None:
            kind, value = token
            if kind == "literal" and value == "|":
                break
            if stop_at is not None and kind == "literal" and value == stop_at:
                break

            # The shorthand `<, ...>` means a comma followed by another copy
            # of the preceding item. Handle it explicitly; `...` is not a
            # standalone atom and must never be allowed to create an empty rule.
            if (
                value == "<"
                and self.angle_optional
                and items
                and self.tokens[self.pos : self.pos + 4]
                == [("literal", "<"), ("literal", ","), ("repeat", "..."), ("literal", ">")]
            ):
                self.pos += 4
                items.append(
                    {"type": "repeat", "content": simplify_sequence([{"type": "literal", "value": ","}, items[-1]])}
                )
                continue

            # Inline alternatives are a local atom-level choice, not a
            # production-level alternative. Consume only the configured run.
            atom = self.parse_atom(stop_at)
            if self.peek() is not None and self.peek()[0] == "inline_pipe":
                choices = [atom]
                while self.peek() is not None and self.peek()[0] == "inline_pipe":
                    self.take()
                    choices.append(self.parse_atom(stop_at))
                atom = choices[0] if len(choices) == 1 else {"type": "choice", "alternatives": choices}

            # A postfix ellipsis repeats the immediately preceding item/group.
            # In `<, item> ...`, the optional wrapper is the repeated unit.
            if self.peek() == ("repeat", "..."):
                self.take()
                if atom.get("type") == "optional":
                    atom = {"type": "repeat", "content": atom["content"]}
                elif value == ";":
                    items.append(atom)
                    atom = {"type": "repeat", "content": simplify_sequence(items)}
                    items = []
                else:
                    atom = {"type": "repeat", "content": atom}
            items.append(atom)

        if not items:
            raise ValueError(
                f"{self.source}: empty alternative at token {self.pos}, "
                f"stop={stop_at!r}, next={self.tokens[self.pos : self.pos + 8]!r}"
            )
        return simplify_sequence(items)


def parse_syntax(
    node: etree._Element,
    source: str,
    angle_optional: bool = True,
    operator_mode: bool = False,
    inline_pipe_occurrences=(),
    expected_pipe_count=None,
) -> dict[str, Any]:
    return EBNFParser(
        xml_tokens(node, operator_mode=operator_mode),
        source,
        angle_optional=angle_optional,
        inline_pipe_occurrences=inline_pipe_occurrences,
        expected_pipe_count=expected_pipe_count,
    ).parse()


def find_production_example(
    section: etree._Element,
    name: str,
) -> etree._Element:
    matches = []

    for example in section.iter():
        if tag(example) != "example":
            continue

        first_pre = next((child for child in example if tag(child) == "pre"), None)
        if first_pre is None:
            continue

        first = next(
            (child for child in first_pre if tag(child) is not None),
            None,
        )
        if first is not None and tag(first) == "var" and node_text(first) == name:
            matches.append(example)

    if len(matches) != 1:
        raise ValueError(f"Expected one production example for {name!r}; found {len(matches)}")
    return matches[0]


def parse_production(
    section: etree._Element,
    name: str,
    *,
    layout: str = "single_pre",
    inline_pipes=(),
    pipe_count: int | None = None,
    trailing_pipe: bool = False,
) -> dict[str, Any]:
    example = find_production_example(section, name)
    pres = [child for child in example.iter() if tag(child) == "pre"]
    if layout == "single_pre":
        if len(pres) != 1:
            raise ValueError(f"{name}: expected one preformatted block; found {len(pres)}")
    elif layout == "grouped_pre":
        if len(pres) != 2:
            raise ValueError(f"{name}: expected header and grouped body pre blocks; found {len(pres)}")
    else:
        raise ValueError(f"{name}: unknown production layout {layout!r}")

    all_tokens: list[tuple[str, str]] = []
    for pre in pres:
        all_tokens.extend(xml_tokens(pre))

    header = [("reference", name), ("literal", ":")]
    if all_tokens[:2] != header:
        raise ValueError(f"{name}: expected production header {header!r}, got {all_tokens[:4]!r}")
    body_tokens = all_tokens[2:]

    if not body_tokens:
        raise ValueError(f"{name}: production body is empty")

    if trailing_pipe:
        if body_tokens[-1] != ("literal", "|"):
            raise ValueError(f"{name}: configured trailing pipe was not found")
        body_tokens = body_tokens[:-1]

    syntax = EBNFParser(
        body_tokens,
        name,
        inline_pipe_occurrences=inline_pipes,
        expected_pipe_count=pipe_count,
    ).parse()
    return {"name": name, "kind": "production", "syntax": syntax}


def find_definition_table(section: etree._Element, name: str) -> etree._Element:
    labels = []

    for child in section:
        if tag(child) != "para":
            continue
        first = next((node for node in child if tag(node) is not None), None)
        if first is not None and tag(first) == "var" and node_text(first) == name:
            labels.append(child)

    if len(labels) != 1:
        raise ValueError(f"Expected one definition label for {name!r}; found {len(labels)}")

    siblings = list(section)
    start = siblings.index(labels[0]) + 1

    for sibling in siblings[start:]:
        sibling_tag = tag(sibling)
        if sibling_tag == "ftable":
            return sibling
        if sibling_tag in {"noindent", "para"}:
            continue
        if sibling_tag is not None:
            break

    raise ValueError(f"No ftable follows definition {name!r}")


def find_single_table(section: etree._Element, name: str) -> etree._Element:
    tables = [child for child in section if tag(child) == "ftable"]
    if len(tables) != 1:
        raise ValueError(f"Expected one ftable for {name!r}; found {len(tables)}")
    return tables[0]


def table_signature(tableterm: etree._Element) -> etree._Element:
    """Prefer the indexterm syntax; visible itemformat repeats it verbatim."""
    indexterms = [node for node in tableterm.iter() if tag(node) == "indexterm"]
    if len(indexterms) > 1:
        raise ValueError("A tableterm contains multiple indexterm signatures")
    if indexterms:
        return indexterms[0]

    # Fallback for entries without an indexterm.
    itemformat = next(
        (node for node in tableterm.iter() if tag(node) == "itemformat"),
        None,
    )
    return itemformat if itemformat is not None else tableterm


def parse_table(
    table: etree._Element,
    name: str,
    *,
    inline_pipes=None,
    expected_pipe_counts=None,
) -> dict[str, Any]:
    inline_pipes = inline_pipes or {}
    expected_pipe_counts = expected_pipe_counts or {}
    forms = []

    for row in table:
        if tag(row) != "tableentry":
            continue

        row_number = len(forms) + 1
        term = next((child for child in row if tag(child) == "tableterm"), None)
        if term is None:
            raise ValueError(f"{name}: tableentry has no tableterm")

        signature = table_signature(term)
        pipe_count = sum(
            token == ("literal", "|") for token in xml_tokens(signature, operator_mode=name.startswith("operator-"))
        )
        if pipe_count and row_number not in expected_pipe_counts:
            raise ValueError(
                f"{name} table form {row_number}: found {pipe_count} pipe tokens "
                "without an explicit per-form pipe policy"
            )
        forms.append(
            parse_syntax(
                signature,
                f"{name} table form {len(forms) + 1}",
                angle_optional=not name.startswith("operator-"),
                operator_mode=name.startswith("operator-"),
                inline_pipe_occurrences=inline_pipes.get(row_number, set()),
                expected_pipe_count=expected_pipe_counts.get(row_number),
            )
        )

    if not forms:
        raise ValueError(f"{name}: no tableentry forms found")

    if name.startswith("operator-"):
        kind = "operator_set"
    elif name == "built-in-function":
        kind = "function_set"
    else:
        kind = "command_set"

    return {"name": name, "kind": kind, "forms": forms}


def parse_comments(section: etree._Element) -> dict[str, Any]:
    delimiters = []
    for child in section:
        if tag(child) == "findex":
            value = node_text(child)
            if value:
                delimiters.append(value)

    rules = []
    for delimiter in delimiters:
        if "," in delimiter:
            start, end = (part.strip() for part in delimiter.split(",", 1))
            rules.append({"type": "block_comment", "start": start, "end": end})
        else:
            rules.append({"type": "line_comment", "start": delimiter})

    if not rules:
        raise ValueError("Could not find comment delimiters")
    return {"name": "comment-delimiters", "kind": "lexical_rules", "rules": rules}


def add_named_table(entries, section, name, *, inline_pipes=None, pipe_counts=None):
    table = find_definition_table(section, name)
    entries.append(
        parse_table(
            table,
            name,
            inline_pipes=inline_pipes,
            expected_pipe_counts=pipe_counts,
        )
    )


def add_section_table(entries, section, name, *, inline_pipes=None, pipe_counts=None):
    table = find_single_table(section, name)
    entries.append(
        parse_table(
            table,
            name,
            inline_pipes=inline_pipes,
            expected_pipe_counts=pipe_counts,
        )
    )


def extract_manual(root: etree._Element, source: Path) -> dict[str, Any]:
    """Extract Chapter 5 in Manual order. Policies are stated beside each rule."""
    chapter = find_chapter(root)
    entries = []

    # --------------------------------------------------------------
    # 5.1 General scripting commands / Comments
    # --------------------------------------------------------------
    general = section_at(chapter, ["General scripting commands"])
    entries.append(parse_comments(section_at(general, ["Comments"])))

    # 5.1.2 Floating point expressions
    floating = section_at(general, ["Floating point expressions"])
    entries.append(parse_production(floating, "expression", pipe_count=24))
    entries.append(parse_production(floating, "expression-list", pipe_count=0))
    entries.append(
        parse_production(
            floating,
            "expression-list-item",
            inline_pipes={18, 19, 20, 22, 23, 24, 26, 32, 33, 35, 36, 38, 39, 42, 43, 44, 46, 47, 48, 50, 51, 52},
            pipe_count=53,
            trailing_pipe=True,
        )
    )
    entries.append(
        parse_production(
            floating,
            "expression-list-or-all",
            pipe_count=1,
        )
    )

    # 5.1.3 String expressions
    strings = section_at(general, ["String expressions"])
    entries.append(
        parse_production(
            strings,
            "string-expression",
            inline_pipes={28, 29, 30},
            pipe_count=32,
        )
    )
    entries.append(parse_production(strings, "string-expression-list", pipe_count=0))

    # 5.1.4 Color expressions
    colors = section_at(general, ["Color expressions"])
    entries.append(parse_production(colors, "color-expression", pipe_count=3))

    # 5.1.5 Operators: operator spellings are table signatures, not productions.
    operators = section_at(general, ["Operators"])
    add_named_table(entries, operators, "operator-unary-left")
    add_named_table(entries, operators, "operator-unary-right")
    add_named_table(entries, operators, "operator-binary")
    add_named_table(entries, operators, "operator-ternary-left")
    add_named_table(entries, operators, "operator-ternary-right")

    # 5.1.6 Built-in functions
    functions = section_at(general, ["Built-in functions"])
    add_named_table(entries, functions, "built-in-function")

    # 5.1.7--5.1.9 General command tables
    macros = section_at(general, ["User-defined macros"])
    add_section_table(entries, macros, "user-defined-macros", inline_pipes={1: {0}, 3: {0}}, pipe_counts={1: 1, 3: 1})
    loops = section_at(general, ["Loops and conditionals"])
    add_section_table(entries, loops, "loops-and-conditionals")
    other_general = section_at(general, ["Other general commands"])
    add_section_table(
        entries,
        other_general,
        "other-general-commands",
        inline_pipes={18: {0}, 19: {0}, 36: {0}},
        pipe_counts={18: 1, 19: 1, 36: 1},
    )

    # --------------------------------------------------------------
    # 5.2 Geometry scripting commands
    # --------------------------------------------------------------
    geometry = section_at(chapter, ["Geometry scripting commands"])
    points = section_at(geometry, ["Points"])
    add_section_table(entries, points, "points", pipe_counts={2: 2})
    curves = section_at(geometry, ["Curves"])
    add_section_table(entries, curves, "curves", inline_pipes={7: {0}}, pipe_counts={7: 1, 10: 2})
    surfaces = section_at(geometry, ["Surfaces"])
    add_section_table(entries, surfaces, "surfaces", pipe_counts={8: 2})
    volumes = section_at(geometry, ["Volumes"])
    add_section_table(entries, volumes, "volumes", pipe_counts={11: 2})
    extrusions = section_at(geometry, ["Extrusions"])
    add_named_table(entries, extrusions, "extrude")
    booleans = section_at(geometry, ["Boolean operations"])
    add_named_table(entries, booleans, "boolean")
    entries.append(
        parse_production(
            booleans,
            "boolean-list",
            inline_pipes={0, 1},
            pipe_count=3,
        )
    )
    add_named_table(entries, booleans, "boolean-explicit")
    transformations = section_at(geometry, ["Transformations"])
    add_named_table(entries, transformations, "transform")
    other_geometry = section_at(geometry, ["Other geometry commands"])
    add_section_table(
        entries,
        other_geometry,
        "other-geometry-commands",
        inline_pipes={3: {0, 1, 2}, 4: {0, 1, 2}, 5: {0, 1, 2}, 6: {0, 1, 2}, 8: {0, 1, 2}, 10: {0}},
        pipe_counts={3: 3, 4: 3, 5: 3, 6: 3, 8: 3, 10: 1},
    )

    # --------------------------------------------------------------
    # 5.3 Mesh scripting commands
    # --------------------------------------------------------------
    mesh = section_at(chapter, ["Mesh scripting commands"])
    mesh_sizes = section_at(mesh, ["Mesh element sizes"])
    add_section_table(entries, mesh_sizes, "mesh-element-sizes", inline_pipes={3: {0, 1}}, pipe_counts={3: 2})
    structured = section_at(mesh, ["Structured grids"])
    add_section_table(
        entries, structured, "structured-grids", inline_pipes={8: {0, 1, 2, 3, 4}}, pipe_counts={8: 5, 9: 4}
    )
    entries.append(
        parse_production(
            structured,
            "layers",
            layout="grouped_pre",
            pipe_count=2,
        )
    )
    other_mesh = section_at(mesh, ["Other mesh commands"])
    add_section_table(
        entries,
        other_mesh,
        "other-mesh-commands",
        inline_pipes={
            7: {0, 1},
            12: {0},
            13: {0, 1},
            16: {0, 1},
            17: {0},
            20: {0, 1, 2},
            26: {0, 1, 2},
            30: {0},
            31: {0},
        },
        pipe_counts={7: 2, 12: 1, 13: 2, 16: 2, 17: 1, 20: 3, 26: 3, 30: 1, 31: 1},
    )

    # --------------------------------------------------------------
    # 5.4 Post-processing scripting commands
    # --------------------------------------------------------------
    post = section_at(chapter, ["Post-processing scripting commands"])
    add_section_table(
        entries, post, "post-processing-commands", inline_pipes={14: {0}}, pipe_counts={5: 1, 7: 1, 14: 1}
    )

    return {
        "schema_version": 2,
        "source": source.name,
        "chapter": CHAPTER_TITLE,
        "entries": entries,
    }


def write_output(data: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)

    if output.suffix == ".js":
        # grammar.js is CommonJS in the standard Tree-sitter setup.
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        output.write_text(
            f"// Generated by parse_manual.py. Do not edit by hand.\nmodule.exports = {payload};\n",
            encoding="utf-8",
        )
    elif output.suffix == ".json":
        output.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    else:
        raise ValueError("Output extension must be .js or .json")


def main() -> int:
    cli = argparse.ArgumentParser(description="Extract Gmsh grammar definitions from Texinfo XML.")
    cli.add_argument("--xml", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()

    result = extract_manual(load_xml(args.xml), args.xml)
    write_output(result, args.output)

    print(f"Output: {args.output}")
    print(f"Entries: {len(result['entries'])}")
    for entry in result["entries"]:
        count = len(entry.get("forms", []))
        suffix = f", {count} forms" if count else ""
        print(f"  {entry['name']}: {entry['kind']}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
