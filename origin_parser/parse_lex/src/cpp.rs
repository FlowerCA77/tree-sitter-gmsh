#[derive(Debug, Clone)]
pub enum Statement {
    Compound(Vec<Statement>),
    Expression(String),
    Return(Option<String>),
    If {
        condition: String,
        then_branch: Box<Statement>,
        else_branch: Option<Box<Statement>>,
    },
    Switch {
        condition: String,
        body: Vec<Statement>,
    },
    Loop(String),
    Break,
    Continue,
    Declaration(String),
    Unknown(String),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CppLexState {
    Normal,
    String,
    Character,
    LineComment,
    BlockComment,
}
