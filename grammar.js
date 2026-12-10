/**
 * @file Gmsh scripting language grammar for tree-sitter
 * @author FlowerCA77 <ca538468142@outlook.com>
 * @license GPL-3.0-only
 */

/// <reference types="tree-sitter-cli/dsl" />
// @ts-check

import manual from "./assets/manual-source.json" with { type: "json" };

import { extract, collect_manual_references, find_undefined_references } from "./grammar/extract.ts";
import { append_supplement_rules } from "./grammar/supplement.ts";
import { patch_rules } from "./grammar/patch.ts";
import { repair_conflicts, apply_precedence, conflicts } from "./grammar/ambiguity.ts";

const patched_rules = patch_rules(append_supplement_rules(extract(manual.entries)));

const missing_patched = find_undefined_references(collect_manual_references(manual.entries), patched_rules);

if (missing_patched.size > 0) {
    throw new Error("Unresolved Manual references:\n" + [...missing_patched].map((name) => `  - ${name}`).join("\n"));
}

const repaired_rules = apply_precedence(repair_conflicts(patched_rules));

export default grammar({ name: "gmsh", extras: $ => [/\s/, $.comment], conflicts, rules: repaired_rules });
