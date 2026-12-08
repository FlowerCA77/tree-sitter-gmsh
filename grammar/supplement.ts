function entity_list($: any, dimensions: string[]): any {
    return repeat1(seq(optional("Physical"), choice(...dimensions), "{", $.expression_list_or_all, "}", ";"));
}


export function append_supplement_rules(
    rules: Record<string, any>,
): Record<string, any> {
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

    const supplements: Record<string, any> = {
        source_file: ($: any) => repeat(choice(...command_rule_names.map((name) => $[name]))),

        extrude_list: ($: any) => entity_list($, ["Point", "Curve", "Surface"]),

        transform_list: ($: any) => choice(
            entity_list($, ["Point", "Curve", "Surface", "Volume"]),
            seq("Duplicata", "{", entity_list($, ["Point", "Curve", "Surface", "Volume"]), "}"),
            $.transform,
        ),

        real: (_: any) => token(/[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/),

        string: (_: any) => token(/[a-zA-Z_][a-zA-Z0-9_]*/),

        number_option: (_: any) => token(/[a-zA-Z_][a-zA-Z0-9_]*/),

        string_option: (_: any) => token(/[a-zA-Z_][a-zA-Z0-9_]*/),

        color_option: (_: any) => token(/[a-zA-Z_][a-zA-Z0-9_]*/),

        expression_char: (_: any) => token(/[^\]]+/),

        onelab_options: ($: any) => seq("{", repeat(choice($.string, $.expression, ",", ";", "=",)), "}"),
    };

    // Supplements must not silently overwrite extracted rules.
    const collisions = Object.keys(supplements).filter((name) => name in rules);

    if (collisions.length > 0) {
        throw new Error(`Supplement rules already exist:\n` + collisions.map((name) => `  - ${name}`).join("\n"));
    }

    return { ...supplements, ...rules };
}
