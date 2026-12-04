/**
 * @file Gmsh grammar for tree-sitter
 * @author FlowerCA77 <ca538468142@outlook.com>
 * @license GPL-3.0-only
 */

/// <reference types="tree-sitter-cli/dsl" />
// @ts-check

// const generated = require("./origin_parser/output/rules");

export default grammar({
    name: "gmsh",
    rules: {
        source_file: ($) => "Hello, world!",
    },
});
