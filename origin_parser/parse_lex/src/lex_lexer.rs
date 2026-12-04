use crate::cpp::CppLexState;
use crate::error::LexLexerError;
use crate::lex_parser::*;

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub enum LexTokenKind {
    SectionDelimiter,
    PrologueBegin,
    PrologueEnd,
    Option,
    StartCondition,

    Identifier,
    Pattern,

    ActionBegin,
    ActionEnd,
    ActionSeparator,

    Whitespace,
    Comment,

    CppSource,

    Unknown,
    EOF,
}

#[derive(Debug, Clone)]
pub struct LexToken {
    pub kind: LexTokenKind,
    pub lexeme: String,
    pub line: usize,
    pub column: usize,
}

pub struct LexLexer<'a> {
    source: &'a str,
    cursor: usize,
}

impl<'a> LexLexer<'a> {
    pub fn new(source: &'a str) -> Self {
        Self { source, cursor: 0 }
    }

    fn peek(&self) -> Option<char> {
        self.source[self.cursor..].chars().next()
    }

    fn advance(&mut self) -> Option<char> {
        let ch = self.peek()?;
        self.cursor += ch.len_utf8();
        Some(ch)
    }

    fn eat(&mut self, expected: char) -> Option<char> {
        if self.peek() == Some(expected) {
            self.advance()
        } else {
            None
        }
    }

    fn is_eof(&self) -> bool {
        self.cursor >= self.source.len()
    }
}

impl<'a> LexLexer<'a> {
    fn scan_cpp_until(&mut self, terminator: &str) -> Result<LexCppSource, LexLexerError> {
        let span0 = self.cursor;
        let mut depth = 0usize;
        let mut state = CppLexState::Normal;

        loop {
            if state == CppLexState::Normal
                && depth == 0
                && self.source[self.cursor..].starts_with(terminator)
            {
                break;
            }

            let c = self.advance().ok_or(LexLexerError)?;

            match state {
                CppLexState::Normal => match c {
                    '\"' => state = CppLexState::String,
                    '\'' => state = CppLexState::Character,
                    '/' => match self.peek() {
                        Some('/') => {
                            self.advance();
                            state = CppLexState::LineComment;
                        }
                        Some('*') => {
                            self.advance();
                            state = CppLexState::BlockComment;
                        }
                        _ => {}
                    },
                    '{' => depth += 1,
                    '}' => {
                        if depth == 0 {
                            return Err(LexLexerError);
                        }
                        depth -= 1;
                    }
                    _ => {
                        continue;
                    }
                },
                CppLexState::String => match c {
                    '\\' => {
                        self.advance().ok_or(LexLexerError)?;
                    }
                    '\"' => state = CppLexState::Normal,
                    _ => {}
                },
                CppLexState::Character => match c {
                    '\\' => {
                        self.advance().ok_or(LexLexerError)?;
                    }
                    '\'' => state = CppLexState::Normal,
                    _ => {}
                },
                CppLexState::LineComment => {
                    if matches!(c, '\n' | '\r') {
                        state = CppLexState::Normal;

                        if c == '\r' && self.peek() == Some('\n') {
                            self.advance();
                        }
                    }
                }
                CppLexState::BlockComment => {
                    if c == '*' && self.peek() == Some('/') {
                        self.advance();
                        state = CppLexState::Normal;
                    }
                }
            }
        }

        Ok(LexCppSource {
            span: LexSpan {
                start: span0,
                end: self.cursor,
            },
        })
    }
}

impl<'a> LexLexer<'a> {
    /// Parse
    /// ```flex
    /// %{
    ///     <prologue>
    /// %}
    /// ```
    fn scan_prologue(&mut self) -> Result<LexCppSource, LexLexerError> {
        self.eat('%').ok_or(LexLexerError)?;
        self.eat('{').ok_or(LexLexerError)?;
        let prologue = self.scan_cpp_until("%}")?;
        self.eat('%').ok_or(LexLexerError)?;
        self.eat('}').ok_or(LexLexerError)?;

        Ok(prologue)
    }

    fn scan_definition(&mut self) -> Result<LexDefinition, LexLexerError> {
        todo!()
    }

    fn scan_pattern(&mut self) -> Result<LexPattern, LexLexerError> {
        todo!()
    }

    fn scan_action(&mut self) -> Result<LexAction, LexLexerError> {
        todo!()
    }

    fn scan_usercode(&mut self) -> Result<LexCppSource, LexLexerError> {
        todo!()
    }
}
