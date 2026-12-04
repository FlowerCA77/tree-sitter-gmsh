use crate::cpp;
use crate::error::LexParserError;
use crate::lex_lexer::LexLexer;

#[derive(Debug, Clone)]
pub struct LexIdentifier {
    pub name: String,
}

#[derive(Debug, Clone)]
pub struct LexPattern {
    pub pattern: String,
}

#[derive(Debug, Clone)]
pub struct LexOption {
    pub source: String,
}

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord)]
pub enum LexSCDKind {
    Inclusive,
    Exclusive,
}

#[derive(Debug, Clone)]
pub struct LexSpan {
    pub start: usize,
    pub end: usize,
}

#[derive(Debug, Clone)]
pub struct LexCppSource {
    pub span: LexSpan,
}

#[derive(Debug, Clone)]
pub enum LexCppNode {
    Statement(cpp::Statement),
    Source(LexCppSource),
}

#[derive(Debug, Clone)]
pub enum LexStartCondition {
    All,
    Names(Vec<LexIdentifier>),
}

#[derive(Debug, Clone)]
pub enum LexAction {
    CppBlock(Vec<LexCppNode>),
    CppStatement(LexCppNode),
}

#[derive(Debug, Clone)]
pub struct LexRule {
    pub start_condition: Option<LexStartCondition>,
    pub pattern: LexPattern,
    pub action: Option<LexAction>,
}

#[derive(Debug, Clone)]
pub enum LexDefinition {
    MacroDefinition(LexIdentifier, LexPattern),
    OptionDefinition(Vec<LexOption>),
    StartConditionDefinition(LexSCDKind, Vec<LexIdentifier>),
    OtherDefinition,
}

#[derive(Debug, Clone)]
pub struct Lex {
    pub prologue: Option<LexCppSource>,
    pub definitions: Vec<LexDefinition>,
    pub rules: Vec<LexRule>,
    pub usercode: Option<LexCppSource>,
}

pub struct Parser<'a> {
    lexer: LexLexer<'a>,
}

impl<'a> Parser<'a> {
    pub fn parse(&mut self) -> Result<Lex, LexParserError> {
        todo!()
    }
}
