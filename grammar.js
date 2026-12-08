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

const extracted_rules = extract(manual.entries);
const extended_rules = append_supplement_rules(extracted_rules);
const patched_rules = patch_rules(extended_rules);

const references = collect_manual_references(manual.entries);
const missing_extracted = find_undefined_references(references, extracted_rules);
const missing_extended = find_undefined_references(references, extended_rules);
const missing_patched = find_undefined_references(references, patched_rules);

console.log("Missing references:");
console.log("  Extract:    ", [...missing_extracted]);
console.log("  Supplement: ", [...missing_extended]);
console.log("  Patch:      ", [...missing_patched]);

if (missing_patched.size > 0) {
    throw new Error("Unresolved Manual references");
}

export default grammar({ name: "gmsh", extras: ($) => [/\s/, $.comment], rules: patched_rules });
