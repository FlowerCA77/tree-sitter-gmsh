use std::fmt;

#[derive(Debug, Clone)]
pub struct LexLexerError;

impl fmt::Display for LexLexerError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "LexError")
    }
}

#[derive(Debug, Clone)]
pub struct LexParserError;

impl fmt::Display for LexParserError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "LexError")
    }
}
