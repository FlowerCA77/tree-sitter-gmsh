/// <reference types="tree-sitter-cli/dsl" />

import type { ChoiceNode, ManualDocument, ManualEntry, ManualNode, SequenceNode } from "./types/manual.ts";


function normalize_node(node: ManualNode): ManualNode {
    if (
        node.type === "sequence" &&
        node.items.length === 3 &&
        node.items[0].type === "literal" && node.items[0].value === '"' &&
        node.items[1].type === "reference" && node.items[1].name === "string" &&
        node.items[2].type === "literal" && node.items[2].value === '"'
    ) {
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

function normalize_builtin_function(node: SequenceNode): ChoiceNode {
    const normalized = normalize_node(node);

    if (normalized.type !== "sequence") {
        throw new Error("Expected a sequence node");
    }

    const items = normalized.items;

    return {
        type: "choice",
        alternatives: [
            normalized,
            {
                type: "sequence",
                items: [items[0], { type: "literal", value: "[" }, ...items.slice(2, -1), { type: "literal", value: "]" }],
            },
        ],
    };
}

function normalize_entry(entry: ManualEntry): ManualEntry {
    /* deal with builtin function here */

    switch (entry.kind) {
        case "production":
            return { ...entry, syntax: normalize_node(entry.syntax) };

        case "command_set":
        case "operator_set":
        case "function_set":
            return {
                ...entry,
                forms: entry.name === "built-in-function"
                    ? entry.forms.map((form) => normalize_builtin_function(form as SequenceNode))
                    : entry.forms.map(normalize_node),
            };

        case "lexical_rules":
            return entry;
    }
}


export function normalize(manual: ManualDocument): ManualDocument {
    return { ...manual, entries: manual.entries.map(normalize_entry) };
}
