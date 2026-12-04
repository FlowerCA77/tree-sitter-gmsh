import XCTest
import SwiftTreeSitter
import TreeSitterGmsh

final class TreeSitterGmshTests: XCTestCase {
    func testCanLoadGrammar() throws {
        let parser = Parser()
        let language = Language(language: tree_sitter_gmsh())
        XCTAssertNoThrow(try parser.setLanguage(language),
                         "Error loading Gmsh Scripting Language grammar")
    }
}
