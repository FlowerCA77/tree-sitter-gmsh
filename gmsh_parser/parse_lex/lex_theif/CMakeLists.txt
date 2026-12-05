add_library(lex_theif STATIC
    src/adapter.cpp
)

target_compile_features(lex_theif
    PRIVATE
        cxx_std_20
)
