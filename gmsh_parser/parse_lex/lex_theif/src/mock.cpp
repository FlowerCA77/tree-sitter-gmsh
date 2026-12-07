#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "mock.hpp"

int32_t mock_reset(void *context) {
    auto *lexer = static_cast<MockLexer *>(context);
    lexer->state = 1;
    return 0;
}

uint32_t mock_yylex(MockLexer *lexer, const uint8_t *input, size_t input_len, size_t *n_curtok, size_t *n_curpos) {
    if (*n_curpos + 6 <= input_len && input[*n_curpos] == (uint8_t)'r' && input[*n_curpos + 1] == (uint8_t)'e' &&
        input[*n_curpos + 2] == (uint8_t)'j' && input[*n_curpos + 3] == (uint8_t)'e' &&
        input[*n_curpos + 4] == (uint8_t)'c' && input[*n_curpos + 5] == (uint8_t)'t') {
        *n_curpos += 6;
        ++*n_curtok;
        lexer->state = 5;
        return TOKEN_REJECT;
    } else if (*n_curpos + 5 <= input_len && input[*n_curpos] == (uint8_t)'a' && input[*n_curpos + 1] == (uint8_t)'l' &&
               input[*n_curpos + 2] == (uint8_t)'p' && input[*n_curpos + 3] == (uint8_t)'h' &&
               input[*n_curpos + 4] == (uint8_t)'a') {
        *n_curpos += 5;
        ++*n_curtok;
        if (lexer->state != 5) {
            lexer->state *= 2;
            return TOKEN_A;
        } else {
            return (uint32_t)NULL;
        }
    } else if (*n_curpos + 4 <= input_len && input[*n_curpos] == (uint8_t)'b' && input[*n_curpos + 1] == (uint8_t)'e' &&
               input[*n_curpos + 2] == (uint8_t)'t' && input[*n_curpos + 3] == (uint8_t)'a') {
        *n_curpos += 4;
        ++*n_curtok;
        if (lexer->state != 5) {
            lexer->state *= 3;
            return TOKEN_B;
        } else {
            return (uint32_t)NULL;
        }
    } else {
        ++*n_curpos;
        return (uint32_t)NULL;
    }
}

int32_t mock_execute(void *context, const uint8_t *input, size_t input_len, uint32_t *token) {
    auto *lexer = static_cast<MockLexer *>(context);

    size_t n_curtok = 0;
    size_t n_curpos = 0;

    while (n_curpos < input_len) {
        uint32_t newtok = mock_yylex(lexer, input, input_len, &n_curtok, &n_curpos);
        if (!newtok)
            continue;
        if (!token) {
            return 1;
        }
        token[n_curtok - 1] = newtok;
    }

    token[n_curtok] = TOKEN_POSEND;

    return 0;
}

const char *prettyprint(uint32_t tk) {
    switch (tk) {
        case TOKEN_REJECT:
            return "reject";
        case TOKEN_A:
            return "alpha";
        case TOKEN_B:
            return "beta";
        case TOKEN_POSEND:
            return "<END>";
        default:
            return "<unknown>";
    }
}
