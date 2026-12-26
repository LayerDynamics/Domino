#pragma once
#include "../hal/transport.h"
typedef struct {
    uint32_t last_ms;
    uint8_t boot,sequence;
    bool seen,online;
} domino_peer;
void domino_tick(domino_peer *peer,domino_hal io,uint32_t now_ms);
