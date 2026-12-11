/**
 * @file Gmsh scripting language grammar for tree-sitter
 * @author FlowerCA77 <ca538468142@outlook.com>
 * @license GPL-3.0-only
 */

/// <reference types="tree-sitter-cli/dsl" />
// @ts-check

import manual from "./grammar/manual.ts";

import { normalize } from "./grammar/normalize.ts";
import { extract } from "./grammar/extract.ts";
import { append_supplement_rules } from "./grammar/supplement.ts";
import { patch_rules } from "./grammar/patch.ts";
import { repair_conflicts, apply_precedence, conflicts } from "./grammar/ambiguity.ts";

const normalized = normalize(manual);
const extracted = extract(normalized.entries);
const supplemented = append_supplement_rules(extracted);
const patched = patch_rules(supplemented);
const repaired = repair_conflicts(patched);
const rules = apply_precedence(repaired);

export default grammar({ name: "gmsh", conflicts, extras: ($) => [/\s/, $.comment], rules });
