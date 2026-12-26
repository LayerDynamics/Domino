#pragma once
#include <stdbool.h>
// Preflight policy only. A flasher must identify a single physical endpoint.
enum domino_target { UNKNOWN, SERVICE_MCU, USER_MCU };
static inline bool can_program(enum domino_target requested,enum domino_target detected,bool isolated){
    return isolated && (requested==SERVICE_MCU || requested==USER_MCU) && requested==detected;
}
