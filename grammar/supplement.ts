/// <reference types="tree-sitter-cli/dsl" />

function entity_list($: any, dimensions: any[]): any {
    return repeat1(seq(optional("Physical"), choice(...dimensions), "{", $.expression_list_or_all, "}", ";"));
}


export function append_supplement_rules(rules: Record<string, any>): Record<string, any> {
    const command_rule_names = [
        "user_defined_macros",
        "loops_and_conditionals",
        "other_general_commands",
        "points",
        "curves",
        "surfaces",
        "volumes",
        "extrude",
        "boolean",
        "boolean_explicit",
        "transform",
        "other_geometry_commands",
        "mesh_element_sizes",
        "structured_grids",
        "other_mesh_commands",
        "post_processing_commands",
    ];

    const missing_commands = command_rule_names.filter(name => !(name in rules));
    if (missing_commands.length > 0) {
        throw new Error("Undefined source-file command rules:\n" + missing_commands.map((name) => `  - ${name}`).join("\n"));
    }

    const supplements: Record<string, any> = {
        source_file: ($: any) => repeat($.source_file_command),
        source_file_command: ($: any) => $.base_source_file_command,
        base_source_file_command: ($: any) => choice(
            ...command_rule_names.map((name) => $[name]),
            $.indexed_variable_assignment,
            $.field_commands,
        ),
        expression_char: ($: any) => $.string_expression,
        extrude_list: ($: any) => entity_list($, ["Point", $.curve_keyword, "Surface"]),
        transform_list: ($: any) => choice(
            entity_list($, ["Point", $.curve_keyword, "Surface", "Volume"]),
            seq("Duplicata", "{", entity_list($, ["Point", $.curve_keyword, "Surface", "Volume"]), "}"),
            $.transform,
        ),
        real: (_: any) => token(/(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/),
        string: (_: any) => token(/[a-zA-Z_][a-zA-Z0-9_]*/),
        // expression_char: (_: any) => token(/[^\]]+/),
        onelab_options: ($: any) => seq($.onelab_option, repeat(seq(",", $.onelab_option))),
        onelab_option: ($: any) => seq($.string, choice($.expression, $.string_expression)),
        curve_keyword: (_: any) => prec(1, choice("Curve", "Line")),
        entity_keyword: ($: any) => choice("Point", $.curve_keyword, "Surface", "Volume"),
        string_literal: (_: any) => token(choice(seq('"', /[^"]*/, '"'), seq("'", /[^']*/, "'"))),
        indexed_variable_assignment: ($: any) =>
            seq($.string__index, "[", $.expression, "]", choice("=", "+=", "-=", "*=", "/="), $.expression, ";"),
        recursive_list_of_double: ($: any) => seq(
            choice($.expression, $.expression_list_item),
            repeat(seq(",", choice($.expression, $.expression_list_item))),
        ),
        list_of_double_with_braces: ($: any) => choice(
            seq("{", "}"),
            seq("{", $.recursive_list_of_double, "}"),
            seq("-", "{", $.recursive_list_of_double, "}"),
        ),
        list_of_double: ($: any) => choice(
            $.expression,
            $.expression_list_item,
            seq("{", "}"),
            seq("{", $.recursive_list_of_double, "}"),
            seq("-", "{", $.recursive_list_of_double, "}"),
            seq($.expression, "*", "{", $.recursive_list_of_double, "}"),
        ),
        field_commands: ($: any) => choice(
            seq($.string__index, "Field", "=", $.list_of_double, ";"),
            seq("Field", "[", $.expression, "]", "=", $.string_reserved, ";"),
            seq("Field", "[", $.expression, "]", ".", $.string_reserved, "=", $.expression, ";"),
            seq("Field", "[", $.expression, "]", ".", $.string_reserved, "=", $.string_expression, ";"),
            seq("Field", "[", $.expression, "]", ".", $.string_reserved, "=", $.list_of_double_with_braces, ";"),
            seq("Field", "[", $.expression, "]", ".", $.string_reserved, ";"),
        ),
    };

    // Supplements must not silently overwrite extracted rules.
    const collisions = Object.keys(supplements).filter(name => name in rules);
    if (collisions.length > 0) {
        throw new Error(`Supplement rules already exist:\n` + collisions.map(name => `  - ${name}`).join("\n"));
    }

    return { ...supplements, ...rules };
}
