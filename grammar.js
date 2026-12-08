/**
 * @file Gmsh scripting language grammar for tree-sitter
 * @author FlowerCA77 <ca538468142@outlook.com>
 * @license GPL-3.0-only
 */

/// <reference types="tree-sitter-cli/dsl" />
// @ts-check

export default grammar({
  name: "gmsh",

  rules: {
    // TODO: add the actual grammar rules
    source_file: $ => "hello"
  }
});
