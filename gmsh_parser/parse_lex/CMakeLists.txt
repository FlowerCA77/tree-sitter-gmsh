# ---------------------------------------------------------------------------
#  Flex: Gmsh.l -> scanner source
# ---------------------------------------------------------------------------

add_custom_command(
    OUTPUT "${SCANNER_SOURCE}"

    COMMAND "${FLEX_EXECUTABLE}"
        -P gmsh_yy
        -o "${SCANNER_SOURCE}"
        "${GMSH_PARSER_DIR}/Gmsh.l"

    DEPENDS
        "${GMSH_PARSER_DIR}/Gmsh.l"

    COMMENT "Generating Gmsh scanner with Flex"

    VERBATIM
)

add_custom_target(generate_scanner
    DEPENDS "${SCANNER_SOURCE}"
)

# ---------------------------------------------------------------------------
#  C++ lexer adapter
# ---------------------------------------------------------------------------

add_subdirectory(lex_theif)

# ---------------------------------------------------------------------------
#  Rust lexer frontend
# ---------------------------------------------------------------------------

set(LEX_HACKER_DIR "${CMAKE_CURRENT_SOURCE_DIR}/lex_hacker")
set(LEX_HACKER_MANIFEST "${LEX_HACKER_DIR}/Cargo.toml")
set(LEX_HACKER_TARGET_DIR "${CMAKE_CURRENT_BINARY_DIR}/lex_hacker")

add_custom_target(lex_hacker
    COMMAND "${CMAKE_COMMAND}" -E env
        "LEX_THEIF_LIB_DIR=${CMAKE_CURRENT_BINARY_DIR}/lex_theif"
        "${CARGO}" build
            --manifest-path "${LEX_HACKER_MANIFEST}"
            --release
            --locked
            --target-dir "${LEX_HACKER_TARGET_DIR}"

    WORKING_DIRECTORY "${LEX_HACKER_DIR}"

    USES_TERMINAL

    DEPENDS
        "${LEX_HACKER_MANIFEST}"
        "${LEX_HACKER_DIR}/Cargo.lock"
        "${LEX_HACKER_DIR}/build.rs"
        "${LEX_HACKER_DIR}/src/main.rs"

    COMMENT "Building Rust lexer frontend"

    VERBATIM
)

add_dependencies(lex_hacker lex_theif)

# ---------------------------------------------------------------------------
#  Lexer subsystem
# ---------------------------------------------------------------------------

add_custom_target(parse_lex ALL)

add_dependencies(parse_lex
    generate_scanner
    lex_theif
    lex_hacker
)

add_library(gmsh_shared SHARED IMPORTED GLOBAL)

set_target_properties(gmsh_shared PROPERTIES
    IMPORTED_LOCATION
        "${GMSH_BUILD_DIR}/libgmsh.dylib"
)

add_dependencies(gmsh_shared gmsh_build)
