#ifndef LEX_HACKER_H
#define LEX_HACKER_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct HackerEngine HackerEngine;

typedef struct {
    uint32_t abi_version;
    uint32_t flags;
} HackerConfig;

typedef struct {
    void *context;
    int32_t (*reset)(void *context);
    int32_t (*execute)(void *context, const uint8_t *input, size_t input_len, uint32_t *token);
} HackerEnvironment;

HackerEngine *hacker_create(const HackerConfig *config, const HackerEnvironment *environment);

int32_t hacker_run(HackerEngine *engine);

void hacker_destroy(HackerEngine *engine);

#ifdef __cplusplus
}
#endif

#endif
