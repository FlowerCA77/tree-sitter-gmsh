cmake_minimum_required(VERSION 3.25)
project(gmsh_parser LANGUAGES C CXX)

# ---------------------------------------------------------------------------
#  Locate tools
# ---------------------------------------------------------------------------

if(APPLE)
    execute_process(
        COMMAND brew --prefix bison
        OUTPUT_VARIABLE HOMEBREW_BISON_PREFIX
        OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE BREW_BISON_RESULT
    )
    execute_process(
        COMMAND brew --prefix flex
        OUTPUT_VARIABLE HOMEBREW_FLEX_PREFIX
        OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE BREW_FLEX_RESULT
    )

    if(NOT BREW_BISON_RESULT EQUAL 0 OR NOT BREW_FLEX_RESULT EQUAL 0)
        message(FATAL_ERROR "Failed to locate Homebrew Bison/Flex.")
    endif()

    find_program(BISON_EXECUTABLE
        NAMES bison
        HINTS "${HOMEBREW_BISON_PREFIX}/bin"
        NO_DEFAULT_PATH
        REQUIRED
    )

    find_program(FLEX_EXECUTABLE
        NAMES flex
        HINTS "${HOMEBREW_FLEX_PREFIX}/bin"
        NO_DEFAULT_PATH
        REQUIRED
    )
endif()

find_package(BISON 3.8 REQUIRED)
find_package(FLEX 2.6 REQUIRED)
find_package(Python3 3.12 REQUIRED COMPONENTS Interpreter)
find_program(CARGO cargo REQUIRED)
find_program(UV_EXECUTABLE uv REQUIRED)

message(STATUS "Bison: ${BISON_EXECUTABLE} (${BISON_VERSION})")
message(STATUS "Flex: ${FLEX_EXECUTABLE} (${FLEX_VERSION})")
message(STATUS "Python: ${Python3_EXECUTABLE} (${Python3_VERSION})")
message(STATUS "Cargo: ${CARGO}")
message(STATUS "uv: ${UV_EXECUTABLE}")

# ---------------------------------------------------------------------------
#  Project paths
# ---------------------------------------------------------------------------

set(GMSH_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../gmsh")
set(GMSH_PARSER_DIR "${GMSH_DIR}/src/parser")
set(BUILD_DIR "${CMAKE_CURRENT_BINARY_DIR}")
set(GMSH_BUILD_DIR "${CMAKE_CURRENT_BINARY_DIR}/gmsh")
set(GMSH_OBJECT_DIR "${GMSH_BUILD_DIR}/CMakeFiles/shared.dir")
set(GMSH_COMPILE_COMMANDS"${GMSH_BUILD_DIR}/compile_commands.json")
set(GMSH_SCANNER_OBJECT"${GMSH_OBJECT_DIR}/src/parser/Gmsh.yy.cpp.o")
set(PARSER_XML "${BUILD_DIR}/Gmsh.xml")
set(PARSER_JSON "${BUILD_DIR}/Gmsh.parser.json")
set(SCANNER_SOURCE "${BUILD_DIR}/Gmsh.yy.cpp")
set(SYMBOL_REPORT "${BUILD_DIR}/Gmsh.sym.csv")

if(NOT EXISTS "${GMSH_PARSER_DIR}/Gmsh.l"
   OR NOT EXISTS "${GMSH_PARSER_DIR}/Gmsh.y")
    message(FATAL_ERROR
        "Gmsh parser sources not found. "
        "Did you initialize the Gmsh submodule?"
    )
endif()

# ---------------------------------------------------------------------------
#  Bison: Gmsh.y -> XML and parser source
# ---------------------------------------------------------------------------

add_custom_command(
    OUTPUT
        "${PARSER_XML}"
        "${BUILD_DIR}/Gmsh.output"
        "${BUILD_DIR}/Gmsh.tab.cpp"
        "${BUILD_DIR}/Gmsh.tab.hpp"

    COMMAND "${BISON_EXECUTABLE}"
        -p gmsh_yy
        "--output=${BUILD_DIR}/Gmsh.tab.cpp"
        "--defines=${BUILD_DIR}/Gmsh.tab.hpp"
        "--report-file=${BUILD_DIR}/Gmsh.output"
        "--xml=${PARSER_XML}"
        "${GMSH_PARSER_DIR}/Gmsh.y"

    DEPENDS
        "${GMSH_PARSER_DIR}/Gmsh.y"

    COMMENT "Generating Gmsh parser with Bison"

    VERBATIM
)

# ---------------------------------------------------------------------------
#  Python: Bison XML -> parser JSON
# ---------------------------------------------------------------------------

add_custom_command(
    OUTPUT "${PARSER_JSON}"

    COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/parse_yacc.py"
        --input "${PARSER_XML}"
        --output "${PARSER_JSON}"

    DEPENDS
        "${PARSER_XML}"
        "${CMAKE_CURRENT_SOURCE_DIR}/parse_yacc.py"

    COMMENT "Extracting Gmsh grammar"

    VERBATIM
)

add_custom_target(parser ALL
    DEPENDS "${PARSER_JSON}"
)

# ---------------------------------------------------------------------------
#  Build Gmsh as an external project
# ---------------------------------------------------------------------------

include(ExternalProject)

ExternalProject_Add(gmsh_build
    SOURCE_DIR "${GMSH_DIR}"
    BINARY_DIR "${GMSH_BUILD_DIR}"

    CMAKE_GENERATOR Ninja

    CMAKE_ARGS
        -DCMAKE_BUILD_TYPE=Debug
        -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
        -DENABLE_BUILD_DYNAMIC=ON
        -DENABLE_BUILD_LIB=ON
        -DENABLE_PRIVATE_API=ON
        -DENABLE_FLTK=0
        "-DCMAKE_INSTALL_PREFIX:PATH=${GMSH_BUILD_DIR}/install"

    BUILD_COMMAND
        "${CMAKE_COMMAND}" --build <BINARY_DIR> --parallel

    BUILD_BYPRODUCTS
        "${GMSH_BUILD_DIR}/libgmsh.dylib"
        "${GMSH_BUILD_DIR}/libgmsh.a"

    LOG_BUILD FALSE

    USES_TERMINAL_BUILD TRUE

    COMMENT "Configuring and building Gmsh shared target"
)

# ---------------------------------------------------------------------------
#  Lexer subsystem
# ---------------------------------------------------------------------------

add_subdirectory(parse_lex)
