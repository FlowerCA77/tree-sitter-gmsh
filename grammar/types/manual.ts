export interface LiteralNode {
    type: "literal";
    value: string;
}

export interface ReferenceNode {
    type: "reference";
    name: string;
}

export interface SequenceNode {
    type: "sequence";
    items: ManualNode[];
}

export interface ChoiceNode {
    type: "choice";
    alternatives: ManualNode[];
}

export interface OptionalNode {
    type: "optional";
    content: ManualNode;
}

export interface RepeatNode {
    type: "repeat";
    content: ManualNode;
}

export type ManualNode =
    | LiteralNode
    | ReferenceNode
    | SequenceNode
    | ChoiceNode
    | OptionalNode
    | RepeatNode;


export interface ProductionEntry {
    name: string;
    kind: "production";
    syntax: ManualNode;
}

export interface TableEntry {
    name: string;
    kind: "command_set" | "operator_set" | "function_set";
    forms: ManualNode[];
}

export interface BlockCommentRule {
    type: "block_comment";
    start: string;
    end: string;
}

export interface LineCommentRule {
    type: "line_comment";
    start: string;
}

export type ManualLexicalRule =
    | BlockCommentRule
    | LineCommentRule;

export interface LexicalRulesEntry {
    name: string;
    kind: "lexical_rules";
    rules: ManualLexicalRule[];
}

export type ManualEntry =
    | ProductionEntry
    | TableEntry
    | LexicalRulesEntry;


export interface ManualDocument {
    schema_version: 2;
    source: string;
    chapter: string;
    entries: ManualEntry[];
}
