#include "mock.hpp"

int main(int argc, const char *argv[]) {
    // will move to unittest
    struct MockLexer lexer;
    uint32_t *token = (uint32_t *)malloc(256 * sizeof(uint32_t));

    if (argc != 2) {
        fprintf(stderr, "usage: %s <input>\n", argv[0]);
        return 1;
    }

    const char *input = argv[1];

    mock_reset(&lexer);
    mock_execute(&lexer, (const uint8_t *)input, strlen(input), token);

    size_t i = 0;
    fprintf(stderr, "Token stream: \n    ");
    while (token[i] != TOKEN_POSEND) {
        fprintf(stderr, "%s, ", prettyprint(token[i]));
        ++i;
    }
    fprintf(stderr, "%s\n", prettyprint(token[i]));

    free(token);

    uint32_t a = 0, b = 0, s = lexer.state;

    while (s % 2 == 0) {
        s /= 2;
        ++a;
    }

    while (s % 3 == 0) {
        s /= 3;
        ++b;
    }

    if (s != 1) {
        fprintf(stderr, "State: \n    Rejected\n");
        return 1;
    }

    fprintf(stderr, "State: \n    #alpha = %u, #beta = %u\n", a, b);
    return 0;
}
