/// <reference types="tree-sitter-cli/dsl" />

import type { ManualDocument, ManualNode } from "./types/manual.ts";

function normalize_node(node: ManualNode): ManualNode {
    switch (node.type) {
        case "literal":
            if (node.value === "Line" || node.value === "Curve") {
                return { type: "reference", name: "_curve_keyword" };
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
