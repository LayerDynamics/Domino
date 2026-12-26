#pragma once
#include "../c/domino.h"
#include <array>
namespace domino {
inline std::array<uint8_t,6> heartbeat(uint8_t boot,uint8_t sequence){
    std::array<uint8_t,6> out{};
    domino_encode(out.data(),boot,sequence);
    return out;
}
}
