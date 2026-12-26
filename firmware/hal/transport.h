#pragma once
#include <stdint.h>
#include <stdbool.h>
// Nonblocking. Reads at most one complete frame per service tick.
typedef struct {
    void *context;
    bool (*receive)(void *,uint8_t frame[6]);
    void (*service_network)(void *);
} domino_hal;
