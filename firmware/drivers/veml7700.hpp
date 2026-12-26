#pragma once
#include <stdint.h>

// Call only on a bus with an identified VEML7700. Caller owns bus setup.
namespace domino {
template<class Bus> class Ambient {
    Bus& bus;
    static constexpr uint8_t address=0x10;
    bool configured=false;
    uint32_t started=0;
    bool word(uint8_t reg, uint16_t& result) {
        bus.beginTransmission(address);
        if (bus.write(reg)!=1 || bus.endTransmission(false)!=0) return false;
        if (bus.requestFrom(address,uint8_t(2))!=2) return false;
        int low=bus.read(), high=bus.read();
        if (low<0 || high<0) return false;
        result=uint16_t(low | (high<<8));
        return true;
    }
public:
    explicit Ambient(Bus& wire):bus(wire){}
    bool begin(uint32_t ms) {
        configured=false;
        // Disable power saving, then enable ALS at gain 1 and 100 ms.
        for (uint8_t reg : registers) {
            bus.beginTransmission(address);
            if (bus.write(reg)!=1 || bus.write(uint8_t(0))!=1 ||
                bus.write(uint8_t(0))!=1 || bus.endTransmission(true)!=0) return false;
            uint16_t check;
            if (!word(reg,check) || check!=0) return false;
        }
        started=ms;
        return configured=true;
    }
    bool sample(uint32_t ms,uint16_t& counts) {
        uint16_t v;
        if (!configured || uint32_t(ms-started)<250 || !word(4,v) || v==65535) return false;
        counts=v;
        return true;
    }
private:
    const uint8_t registers[2]={3,0};
};
}
