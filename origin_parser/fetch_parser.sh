#!/bin/sh

set -xe

cd "$(dirname "$0")" || exit

wget https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/src/parser/Gmsh.l
wget https://gitlab.onelab.info/gmsh/gmsh/-/raw/master/src/parser/Gmsh.y

bison -v -p gmsh_yy Gmsh.y
