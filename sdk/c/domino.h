#ifndef DOMINO_H
#define DOMINO_H
#include <stdint.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
// Advisory heartbeat only. Never grants permission to actuate.
enum { DOMINO_FRAME_SIZE=6 };
void domino_encode(uint8_t frame[6],uint8_t boot,uint8_t sequence);
bool domino_valid(const uint8_t frame[6]);
#ifdef __cplusplus
}
#endif
#endif
