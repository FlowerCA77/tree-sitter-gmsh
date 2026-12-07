#include <cstddef>
#include <cstdint>

#define TOKEN_A 42
#define TOKEN_B 69

struct MockLexer {
    std::uint32_t state = 0;
};

static int32_t mock_reset(void *context) {
    auto *lexer = static_cast<MockLexer *>(context);
    lexer->state = 0;
    return 0;
}

static int32_t mock_execute(void *context, const uint8_t *input, size_t input_len, uint32_t *token) {
    auto *lexer = static_cast<MockLexer *>(context);
    mock_reset(lexer);

    size_t n_curtok = 0;

    while (n_curtok <= input_len) {
        if (input[n_curtok] == (uint8_t)'a' && input[n_curtok + 1] == (uint8_t)'l' &&
            input[n_curtok + 2] == (uint8_t)'p' && input[n_curtok + 3] == (uint8_t)'h' &&
            input[n_curtok + 4] == (uint8_t)'a') {
            *token = TOKEN_A;
            n_curtok += 5;
            goto exit;
        } else if (input[n_curtok] == (uint8_t)'b' && input[n_curtok + 1] == (uint8_t)'e' &&
                   input[n_curtok + 2] == (uint8_t)'t' && input[n_curtok + 3] == (uint8_t)'a') {
            *token = TOKEN_B;
            n_curtok += 4;
            goto exit;
        } else {
            ++n_curtok;
            continue;
        }
    }

exit:
    return 0;
}
