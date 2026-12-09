/// <reference types="tree-sitter-cli/dsl" />

function to_rule($: any, node: any): any {
    switch (node.type) {
        case "literal":
            return node.value;

        case "reference":
            return $[node.name.replaceAll("-", "_")];

        case "sequence":
            return seq(...node.items.map((item: any) => to_rule($, item)));

        case "choice":
            return choice(...node.alternatives.map((item: any) => to_rule($, item)));

        case "optional":
            return optional(to_rule($, node.content));

        case "repeat":
            return repeat(to_rule($, node.content));

        default:
            throw new Error(`Unknown Manual AST node: ${node.type}`);
    }
}


function lexical_rule_to_rule(rule: any): any {
    switch (rule.type) {
        case "block_comment":
            return seq(rule.start, repeat(choice(/[^*]/, /\*[^/]/)), rule.end);

        case "line_comment":
            return seq(rule.start, optional(/[^\n]+/));

        default:
            throw new Error(`Unknown Manual lexical rule: ${rule.type}`);
    }
}


function entry_to_rules(entry: any): Record<string, any> {
    const name = entry.name.replaceAll("-", "_");

    switch (entry.kind) {
        case "production":
            return { [name]: ($: any) => to_rule($, entry.syntax) };

        case "command_set":
        case "operator_set":
        case "function_set":
            return { [name]: ($: any) => choice(...entry.forms.map((form: any) => to_rule($, form))) };

        case "lexical_rules":
            return { comment: (_: any) => token(choice(...entry.rules.map((rule: any) => lexical_rule_to_rule(rule)))) };

        default:
            throw new Error(`Unknown Manual entry kind: ${entry.kind}`);
    }
}


export function collect_references(node: any, refs = new Set<string>()): Set<string> {
    switch (node.type) {
        case "reference":
            refs.add(node.name.replaceAll("-", "_"));
            break;

        case "sequence":
            for (const item of node.items) {
                collect_references(item, refs);
            }
            break;

        case "choice":
            for (const item of node.alternatives) {
                collect_references(item, refs);
            }
            break;

        case "optional":
        case "repeat":
            collect_references(node.content, refs);
            break;

        case "literal":
            break;

        default:
            throw new Error(`Unknown Manual AST node: ${node.type}`);
    }

    return refs;
}


export function collect_manual_references(entries: any[]): Set<string> {
    const refs = new Set<string>();

    for (const entry of entries) {
        if (entry.kind === "production") {
            collect_references(entry.syntax, refs);
            continue;
        }

        if (Array.isArray(entry.forms)) {
            for (const form of entry.forms) {
                collect_references(form, refs);
            }
        }
    }

    return refs;
}


export function find_undefined_references(references: Set<string>, rules: Record<string, any>): Set<string> {
    const defined = new Set(Object.keys(rules));

    return new Set([...references].filter((name) => !defined.has(name)));
}


export function extract(entries: any[]): Record<string, any> {
    const rules: Record<string, any> = {};

    for (const entry of entries) {
        const generated = entry_to_rules(entry);

        for (const [name, rule] of Object.entries(generated)) {
            if (name in rules) {
                throw new Error(`Duplicate grammar rule: ${name}`);
            }

            rules[name] = rule;
        }
    }

    return rules;
}
