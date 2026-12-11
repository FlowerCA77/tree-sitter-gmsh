/// <reference types="tree-sitter-cli/dsl" />

import type { ManualDocument, ManualNode } from "./types/manual.ts";

function is_string_literal(node: ManualNode): boolean {
    return (
        node.type === "sequence" &&
        node.items.length === 3 &&
        node.items[0].type === "literal" &&
        node.items[0].value === '"' &&
        node.items[1].type === "reference" &&
        node.items[1].name === "string" &&
        node.items[2].type === "literal" &&
        node.items[2].value === '"'
    );
}

function normalize_node(node: ManualNode): ManualNode {
    if (is_string_literal(node)) {
        return {
            type: "reference",
            name: "string_literal",
        };
    }

    switch (node.type) {
        case "literal":
            if (node.value === "Line" || node.value === "Curve") {
                return { type: "reference", name: "curve_keyword" };
            }
            return node;

        case "reference":
            return node;

        case "sequence":
            return { ...node, items: node.items.map(normalize_node) };

        case "choice":
            return { ...node, alternatives: node.alternatives.map(normalize_node) };

        case "optional":
        case "repeat":
            return { ...node, content: normalize_node(node.content) };
    }
}

export function normalize(manual: ManualDocument): ManualDocument {
    return {
        ...manual,
        entries: manual.entries.map((entry) => {
            switch (entry.kind) {
                case "production":
                    return { ...entry, syntax: normalize_node(entry.syntax) };

                case "command_set":
                case "operator_set":
                case "function_set":
                    return { ...entry, forms: entry.forms.map(normalize_node) };

                case "lexical_rules":
                    return entry;
            }
        }),
    };
}
