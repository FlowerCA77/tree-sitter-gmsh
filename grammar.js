/**
 * @file Gmsh grammar for tree-sitter
 * @author FlowerCA77 <ca538468142@outlook.com>
 * @license GPL-3.0-only
 */

/// <reference types="tree-sitter-cli/dsl" />
// @ts-check

export default grammar({
    name: "gmsh",

    rules: {
        // TODO: add the actual grammar rules
        expression: $ => choice(
            // real
            $.real,
            // string
            $.string,
            // string ~ { expression } string [ expression ]
            seq($.string, "~", "{", $.expression, "}", $.string, "[", $.expression, "]"),
            // # string [ ]
            seq("#", $.string, "[", "]"),
            // ( expression )
            seq("(", $.expression, ")"),
            // operator-unary-left expression
            seq($.operator_unary_left, $.expression),
            // expression operator-unary-right
            seq($.expression, $.operator_unary_right),
            // expression operator-binary expression
            seq($.expression, $.operator_binary, $.expression),
            // expression operator-ternary-left expression operator-ternary-right expression
            seq($.expression, $.operator_ternary_left, $.expression, $.operator_ternary_right, $.expression),
            // built-in-function
            $.built_in_function,
            // number-option
            $.number_option,
            // Find(expression-list-item, expression-list-item)
            seq("Find", "(", $.expression_list_item, ",", $.expression_list_item, ")"),
            // StrFind(string-expression, string-expression)
            seq("StrFind", "(", $.string_expression, ",", $.string_expression, ")"),
            // StrCmp(string-expression, string-expression)
            seq("StrCmp", "(", $.string_expression, ",", $.string_expression, ")"),
            // StrLen(string-expression)
            seq("StrLen", "(", $.string_expression, ")"),
            // TextAttributes(string-expression<,string-expression…>)
            seq("TextAttributes", "(", $.string_expression, repeat(seq(",", $.string_expression)), ")"),
            // Exists(string)
            seq("Exists", "(", $.string, ")"),
            // Exists(string~{ expression })
            seq("Exists", "(", $.string, "~", "{", $.expression, "}", ")"),
            // FileExists(string-expression)
            seq("FileExists", "(", $.string_expression, ")"),
            // StringToName(string-expression)
            seq("StringToName", "(", $.string_expression, ")"),
            // S2N(string-expression)
            seq("S2N", "(", $.string_expression, ")"),
            // GetNumber(string-expression <,expression>)
            seq("GetNumber", "(", $.string_expression, optional(seq(",", $.expression)), ")"),
            // GetValue("string", expression)
            seq("GetValue", "(", "\"", $.string, "\"", ",", $.expression, ")"),
            // DefineNumber(expression, onelab-options)
            seq("DefineNumber", "(", $.expression, ",", $.onelab_options, ")")
        )
    },
});
