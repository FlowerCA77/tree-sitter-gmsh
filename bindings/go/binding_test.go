package tree_sitter_gmsh_test

import (
	"testing"

	tree_sitter_gmsh "github.com/FlowerCA77/tree-sitter-gmsh/bindings/go"
	tree_sitter "github.com/tree-sitter/go-tree-sitter"
)

func TestCanLoadGrammar(t *testing.T) {
	language := tree_sitter.NewLanguage(tree_sitter_gmsh.Language())
	if language == nil {
		t.Errorf("Error loading Gmsh Scripting Language grammar")
	}
}
