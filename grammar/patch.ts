export function patch_rules(rules: Record<string, any>): Record<string, any> {
    /**
     * Patch: expr alias
     *
     * Reason:
     * The Gmsh Manual uses `expr` in the syntax of
     * boundary-layer extrusion (Using Index[expr] and
     * Using View[expr]), but does not define an independent
     * `expr` production.
     *
     * Interpretation:
     * Treat `expr` as an informal abbreviation of
     * the existing `expression` production.
     *
     * Source:
     * Gmsh Manual, Structured grids / Extrude boundary layer.
     *
     * Change:
     * Add the missing `expr` rule as an alias of `expression`.
     */
    if ("expr" in rules) {
        throw new Error("Patch conflict: rule 'expr' already exists");
    }

    return { ...rules, expr: ($: any) => $.expression };
}
