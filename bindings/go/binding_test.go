package tree_sitter_gmsh_test

import (
	"testing"

	tree_sitter "github.com/tree-sitter/go-tree-sitter"
	tree_sitter_gmsh "github.com/FlowerCA77/tree-sitter-gmsh.git/bindings/go"
)

func TestCanLoadGrammar(t *testing.T) {
	language := tree_sitter.NewLanguage(tree_sitter_gmsh.Language())
	if language == nil {
		t.Errorf("Error loading Gmsh scripting language grammar")
	}
}
