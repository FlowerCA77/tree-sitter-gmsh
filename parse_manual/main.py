from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from lxml import etree

CHAPTER_TITLE = "Gmsh scripting language"
SECTION_TAGS = {"section", "subsection", "subsubsection"}

# Each item is a semantic definition in the order used by the manual.
# "production" means a Texinfo example; "named-table" means a
# metasyntactic variable followed by an ftable; "table" means a
# section containing exactly one ftable.
SPECS = [
    ("comment-delimiters", ["General scripting commands", "Comments"], "comments"),
    ("expression", ["General scripting commands", "Floating point expressions"], "production"),
    ("expression-list", ["General scripting commands", "Floating point expressions"], "production"),
    ("expression-list-item", ["General scripting commands", "Floating point expressions"], "production"),
    ("expression-list-or-all", ["General scripting commands", "Floating point expressions"], "production"),
    ("string-expression", ["General scripting commands", "String expressions"], "production"),
    ("string-expression-list", ["General scripting commands", "String expressions"], "production"),
    ("color-expression", ["General scripting commands", "Color expressions"], "production"),
    ("operator-unary-left", ["General scripting commands", "Operators"], "named-table"),
    ("operator-unary-right", ["General scripting commands", "Operators"], "named-table"),
    ("operator-binary", ["General scripting commands", "Operators"], "named-table"),
    ("operator-ternary-left", ["General scripting commands", "Operators"], "named-table"),
    ("operator-ternary-right", ["General scripting commands", "Operators"], "named-table"),
    ("built-in-function", ["General scripting commands", "Built-in functions"], "named-table"),
    ("user-defined-macros", ["General scripting commands", "User-defined macros"], "table"),
    ("loops-and-conditionals", ["General scripting commands", "Loops and conditionals"], "table"),
    ("other-general-commands", ["General scripting commands", "Other general commands"], "table"),
    ("points", ["Geometry scripting commands", "Points"], "table"),
    ("curves", ["Geometry scripting commands", "Curves"], "table"),
    ("surfaces", ["Geometry scripting commands", "Surfaces"], "table"),
    ("volumes", ["Geometry scripting commands", "Volumes"], "table"),
    ("extrude", ["Geometry scripting commands", "Extrusions"], "named-table"),
    ("boolean", ["Geometry scripting commands", "Boolean operations"], "named-table"),
    ("boolean-list", ["Geometry scripting commands", "Boolean operations"], "production"),
    ("boolean-explicit", ["Geometry scripting commands", "Boolean operations"], "named-table"),
    ("transform", ["Geometry scripting commands", "Transformations"], "named-table"),
    ("other-geometry-commands", ["Geometry scripting commands", "Other geometry commands"], "table"),
    ("mesh-element-sizes", ["Mesh scripting commands", "Mesh element sizes"], "table"),
    ("structured-grids", ["Mesh scripting commands", "Structured grids"], "table"),
    ("layers", ["Mesh scripting commands", "Structured grids"], "production"),
    ("other-mesh-commands", ["Mesh scripting commands", "Other mesh commands"], "table"),
    ("post-processing-commands", ["Post-processing scripting commands"], "table"),
]


# The manual uses these XML entities in syntax examples.
ENTITY_LITERALS = {
    "lbrace": "{",
    "rbrace": "}",
    "dots": "...",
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
    """Parse the Manual's compact notation into a small syntax AST."""

    CLOSERS = {"(": ")", "{": "}", "[": "]"}  # noqa: RUF012

    def __init__(
        self,
        tokens: list[tuple[str, str]],
        source: str,
        angle_optional: bool = True,
        operator_mode: bool = False,
    ):
        self.tokens = tokens
        self.source = source
        self.angle_optional = angle_optional
        self.operator_mode = operator_mode
        self.pos = 0

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self) -> tuple[str, str]:
        token = self.peek()
        if token is None:
            raise ValueError(f"{self.source}: unexpected end of syntax")
        self.pos += 1
        return token

    def parse(self) -> dict[str, Any]:
        # A few manual productions end with a typographical trailing "|".
        if self.tokens and self.tokens[-1] == ("literal", "|"):
            self.tokens.pop()

        expression = self.parse_choice(stop_at=None)
        if self.peek() is not None:
            raise ValueError(f"{self.source}: unconsumed token {self.peek()!r} at position {self.pos}")
        return expression

    def parse_choice(self, stop_at: str | None) -> dict[str, Any]:
        alternatives = [self.parse_sequence(stop_at)]
        while self.peek() == ("literal", "|"):
            self.take()
            alternatives.append(self.parse_sequence(stop_at))

        if len(alternatives) == 1:
            return alternatives[0]

        # The manual factors some common suffixes out of keyword choices:
        #   Point | Curve | Surface | Volume { ... }; ... | Delete ;
        # The final keyword's suffix applies to the whole keyword choice.
        def is_label(node: dict[str, Any]) -> bool:
            if node.get("type") == "literal":
                return True
            if node.get("type") == "sequence":
                parts = node.get("items", [])
                return (
                    len(parts) >= 1
                    and parts[-1].get("type") == "literal"
                    and all(part.get("type") in {"literal", "optional"} for part in parts)
                )
            return False

        for end, candidate in enumerate(alternatives):
            if (
                candidate.get("type") != "repeat"
                or not isinstance(candidate.get("content"), dict)
                or candidate["content"].get("type") != "sequence"
            ):
                continue

            repeated_items = candidate["content"]["items"]
            if len(repeated_items) < 2 or not is_label(repeated_items[0]):
                continue

            start = end
            while start > 0 and is_label(alternatives[start - 1]):
                start -= 1

            if start == end:
                continue

            labels = alternatives[start:end] + [repeated_items[0]]
            common = {
                "type": "sequence",
                "items": [
                    {"type": "choice", "alternatives": labels},
                    *repeated_items[1:],
                ],
            }
            factored = {"type": "repeat", "content": common}
            alternatives = alternatives[:start] + [factored] + alternatives[end + 1 :]
            break

        return {"type": "choice", "alternatives": alternatives}

    def parse_atom(self, stop_at: str | None) -> dict[str, Any]:
        token = self.peek()
        if token is None:
            raise ValueError(f"{self.source}: unexpected end of syntax")

        kind, value = token

        if value == "<" and self.angle_optional:
            self.take()
            optional_content = self.parse_choice(stop_at=">")
            if self.peek() != ("literal", ">"):
                raise ValueError(f"{self.source}: optional group opened with '<' but no matching '>'")
            self.take()
            return {"type": "optional", "content": optional_content}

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

        if kind == "repeat":
            raise ValueError(f"{self.source}: repetition marker has no preceding rule")

        if kind == "inline_pipe":
            raise ValueError(f"{self.source}: unexpected inline choice separator")

        self.take()
        return {"type": "literal", "value": value}

    def parse_sequence(self, stop_at: str | None) -> dict[str, Any]:
        items: list[dict[str, Any]] = []

        while (token := self.peek()) is not None:
            kind, value = token  # noqa: RUF059
            if value == "|":
                break
            if stop_at is not None and value == stop_at:
                break

            atom = self.parse_atom(stop_at)

            # "string-expression <, ...>" means a comma followed by
            # another occurrence of the preceding expression.
            if (
                atom.get("type") == "optional"
                and atom.get("content")
                == {
                    "type": "repeat",
                    "content": {"type": "literal", "value": ","},
                }
                and items
            ):
                atom = {
                    "type": "repeat",
                    "content": {
                        "type": "sequence",
                        "items": [
                            {"type": "literal", "value": ","},
                            items[-1],
                        ],
                    },
                }

            # Postfix ellipsis repeats the immediately preceding optional
            # group, or the whole command alternative after a semicolon.
            if self.peek() is not None and self.peek()[0] == "repeat":
                self.take()
                if atom.get("type") == "optional":
                    atom = {"type": "repeat", "content": atom["content"]}
                elif atom == {"type": "literal", "value": ";"}:
                    items.append(atom)
                    atom = {
                        "type": "repeat",
                        "content": simplify_sequence(items),
                    }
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
) -> dict[str, Any]:
    return EBNFParser(
        xml_tokens(node, operator_mode=operator_mode),
        source,
        angle_optional=angle_optional,
        operator_mode=operator_mode,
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
) -> dict[str, Any]:
    example = find_production_example(section, name)
    pres = [child for child in example.iter() if tag(child) == "pre"]

    if not pres:
        raise ValueError(f"{name}: production example has no preformatted block")

    # Most productions keep header and body in one pre block. "layers"
    # is the exceptional case: its header is in the first pre and its body
    # is in a following group/pre block. Concatenate all pre blocks, then
    # remove the leading "name:" header.
    all_tokens: list[tuple[str, str]] = []
    for pre in pres:
        all_tokens.extend(xml_tokens(pre))

    header = [("reference", name), ("literal", ":")]
    if all_tokens[:2] != header:
        raise ValueError(f"{name}: expected production header {header!r}, got {all_tokens[:4]!r}")
    body_tokens = all_tokens[2:]

    if not body_tokens:
        raise ValueError(f"{name}: production body is empty")

    syntax = EBNFParser(body_tokens, name).parse()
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


def parse_table(table: etree._Element, name: str) -> dict[str, Any]:
    forms = []

    for row in table:
        if tag(row) != "tableentry":
            continue

        term = next((child for child in row if tag(child) == "tableterm"), None)
        if term is None:
            raise ValueError(f"{name}: tableentry has no tableterm")

        signature = table_signature(term)
        forms.append(
            parse_syntax(
                signature,
                f"{name} table form {len(forms) + 1}",
                angle_optional=not name.startswith("operator-"),
                operator_mode=name.startswith("operator-"),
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


def extract_entry(
    chapter: etree._Element,
    name: str,
    path: list[str],
    method: str,
) -> dict[str, Any]:
    section = section_at(chapter, path)

    if method == "comments":
        return parse_comments(section)

    if method == "production":
        return parse_production(section, name)

    table = find_definition_table(section, name) if method == "named-table" else find_single_table(section, name)
    return parse_table(table, name)


def extract_manual(root: etree._Element, source: Path) -> dict[str, Any]:
    chapter = find_chapter(root)
    return {
        "schema_version": 2,
        "source": source.name,
        "chapter": CHAPTER_TITLE,
        "entries": [extract_entry(chapter, name, section_path, method) for name, section_path, method in SPECS],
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


def main() -> None:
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


if __name__ == "__main__":
    main()
