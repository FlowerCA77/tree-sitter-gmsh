/// <reference types="tree-sitter-cli/dsl" />

export function repair_conflicts(rules: any): any {
    return rules;
}


export function apply_precedence(rules: any): any {
    return rules;
}


export function conflicts($: any): any[] {
    return [
        /* AUTO_CONFLICTS */
        [$.other_general_commands, $.string__index],
        [$.string_expression, $.user_defined_macros],
        [$.expression, $.string__index],
        [$.string_expression, $.string__index],
        [$.expression, $.expression_list_item, $.string__index],
        [$.expression, $.string_expression],
        [$.expression, $.string_expression, $.string__index],
        [$.expression],
        [$.list_of_double, $.expression_list_item],
        [$.expression, $.expression_list_item],
        [$.expression_list_or_all, $.expression_list_item],
        [$.expression_list_item],
        [$.expression_list_or_all, $.structured_grids],
        [$.recursive_list_of_double, $.expression_list_item],
        [$.expression, $.expression_list_item, $.string_expression, $.string__index],
        [$.string_reserved, $.mesh_element_sizes],
        [$.expression_list_item, $.other_geometry_commands],
        [$.expression_list_item, $.mesh_element_sizes],
        [$.expression_list_item, $.string_expression],
        [$.expression_list],
    ];
}
