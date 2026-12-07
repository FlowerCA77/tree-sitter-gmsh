#pragma once

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#define TOKEN_REJECT 666
#define TOKEN_A 42
#define TOKEN_B 69
#define TOKEN_POSEND 13

struct MockLexer {
    uint32_t state = 1;
};

int32_t mock_reset(void *context);
uint32_t mock_yylex(MockLexer *lexer, const uint8_t *input, size_t input_len, size_t *n_curtok, size_t *n_curpos);
int32_t mock_execute(void *context, const uint8_t *input, size_t input_len, uint32_t *token);
const char *prettyprint(uint32_t tk);
