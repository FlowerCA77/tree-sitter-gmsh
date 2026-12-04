#!/bin/sh

set -xe

cd "$(dirname "$0")" || exit

setuped_flex() (
    brew_flex="$(brew --prefix flex 2>/dev/null)/bin/flex"
    if [ -x "$brew_flex" ]; then
        exec "$brew_flex" "$@"
    else
        exec command flex "$@"
    fi
)

setuped_bison() (
    brew_bison="$(brew --prefix bison 2>/dev/null)/bin/bison"
    if [ -x "$brew_bison" ]; then
        exec "$brew_bison" "$@"
    else
        exec command bison "$@"
    fi
)

setuped_yacc() (
    brew_yacc="$(brew --prefix bison 2>/dev/null)/bin/yacc"
    if [ -x "$brew_yacc" ]; then
        exec "$brew_yacc" "$@"
    else
        exec command yacc "$@"
    fi
)

mkdir -p ./assets/ &&
    cd assets/ &&
    (
        (wget https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/src/parser/Gmsh.l || echo "Failed: Fetch lex") &&
            (wget https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/src/parser/Gmsh.y || echo "Failed: Fetch yacc") &&
            (wget https://gmsh.info/dev/doc/texinfo/gmsh.txt -O Gmsh.txt || echo "Failed: Fetch manual") &&
            (setuped_bison -v -p gmsh_yy Gmsh.y || echo "Failed: Output") &&
            (setuped_bison --xml=Gmsh.xml Gmsh.y || echo "Failed: XML")
    ) &&
    cd ..
