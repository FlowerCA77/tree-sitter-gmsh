/// <reference types="tree-sitter-cli/dsl" />

const patches = [
    {
        id: "expr-alias",
        enabled: true,
        title: "Add expr alias",
        description: "Add expr as an alias of expression.",
        reason: "The Manual uses expr in the boundary-layer extrusion syntax, but does not define an independent expr production.",
        source: "Gmsh Manual / Structured grids / Extrude boundary layer",
        apply: (rules: any) => {
            if ("expr" in rules) {
                throw new Error("Patch conflict: rule 'expr' already exists");
            }
            return { ...rules, expr: ($: any) => $.expression };
        },
    },
    {
        id: "boolean-list-non-empty",
        enabled: true,
        title: "Require at least one entity declaration",
        description: "Replace the zero-or-more repetition in boolean_list with a one-or-more repetition.",
        reason: "The Manual's ellipsis denotes repetition of the preceding entity declaration, which already occurs once in the syntax.",
        source: "Gmsh Manual / Boolean operations / boolean-list",
        apply: (rules: any) => ({
            ...rules,
            boolean_list: ($: any) => choice(
                repeat1(seq(optional("Physical"), choice("Curve", "Surface", "Volume"), "{", $.expression_list_or_all, "}", ";")),
                seq("Delete", ";"),
            ),
        }),
    },
    {
        id: "layers-non-empty",
        enabled: true,
        title: "Require at least one Recombine clause",
        description: "Replace the zero-or-more repetition with one-or-more repetition.",
        reason: "The Manual explicitly presents one Recombine clause before the ellipsis.",
        source: "Gmsh Manual / Mesh scripting commands / Structured grids",
        apply: (rules: any) => ({
            ...rules,
            layers: ($: any) => choice(
                seq("Layers", "{", $.expression, "}"),
                seq("Layers", "{", "{", $.expression_list, "}", ",", "{", $.expression_list, "}", "}"),
                repeat1(seq("Recombine", optional($.expression), ";")),
            ),
        }),
    },
    {
        id: "option-expression",
        enabled: true,
        title: "...",
        description: "...",
        reason: "...",
        source: "...",
        apply: (rules: any) => ({
            ...rules,
            string_reserved: ($: any) => choice($.string, "Min", "Max", "Step", "Box", "Cylinder"),

            string__index: ($: any) => seq(
                choice($.string, seq("StringToName", "[", $.string_expression, "]")),
                repeat(seq("~", "{", $.expression, "}"))
            ),

            string_option: ($: any) => seq(
                $.string__index,
                optional(seq("[", $.expression, "]")),
                ".",
                $.string_reserved,
                "=",
                $.string_expression,
                ";",
            ),

            number_option: ($: any) => seq(
                $.string__index,
                optional(seq("[", $.expression, "]")),
                ".",
                $.string_reserved,
                choice(seq(choice("=", "+=", "-=", "*=", "/="), $.expression), "++", "--"),
                ";",
            ),

            color_option: ($: any) => seq(
                $.string__index,
                optional(seq("[", $.expression, "]")),
                ".",
                "Color",
                ".",
                $.string_reserved,
                "=",
                $.color_expression,
                ";",
            ),

            source_file_command: ($: any) => choice($.base_source_file_command, $.number_option, $.string_option, $.color_option),
        }),
    },
    {
        id: "curve-keyword-alias",
        enabled: true,
        title: "Unify Line and Curve keywords",
        description: "...",
        reason: "Gmsh lexer maps Line to the same token as Curve; the Manual extraction preserves both spellings as separate terminals.",
        source: "Gmsh Source Code / gmsh / src / parser / Gmsh.l",
        apply: (rules: any) => { ... },
    },
];

export function patch_rules(rules: Record<string, any>): Record<string, any> {
    return patches.reduce((current, patch) => patch.enabled ? patch.apply(current) : current, rules);
}
