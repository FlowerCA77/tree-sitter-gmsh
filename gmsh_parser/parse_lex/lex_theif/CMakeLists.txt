add_executable(lex_theif
    src/main.cpp
    src/mock.cpp
    src/rule_inventory.cpp
    src/action_analyzer.cpp
    src/l1_extractor.cpp
    src/fake_gmsh.cpp
    src/lexer_api.cpp
    src/pipeline.cpp
)

target_link_libraries(lex_theif
    PRIVATE
        gmsh_shared
        # FIXME: there's a custom target to make it, but ninja still says no rule to make it:
        # "${LEX_HACKER_TARGET_DIR}/release/liblex_hacker.a"
)

target_include_directories(lex_theif
    PUBLIC
        "${CMAKE_CURRENT_SOURCE_DIR}/include"
    PRIVATE
        "${CMAKE_CURRENT_SOURCE_DIR}/src"
        "${GMSH_DIR}/src"
)

target_compile_features(lex_theif
    PRIVATE
        cxx_std_20
)

add_dependencies(lex_theif gmsh_build)

include(CTest)

if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
