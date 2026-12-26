#pragma once
#include <stdint.h>
#include <stddef.h>

// ROBOTIS Protocol 2.0, fixed-size reads and Sync Writes to three XL330s.
// All requests are bounded register transactions. Reject stuffed replies
// outside the supported schema instead of interpreting truncated data.
namespace xl330 {
inline uint16_t crc(const uint8_t *p, size_t n) {
    uint16_t c=0;
    while (n--) {
        c ^= uint16_t(*p++) << 8;
        for (unsigned i=0; i<8; ++i)
            c=uint16_t((c<<1) ^ ((c&0x8000) ? 0x8005 : 0));
    }
    return c;
}

template<class Port>
class Bus {
    Port &port;

    bool issue(uint8_t id, const uint8_t *data, size_t size) {
        uint8_t request[64]={255,255,253,0,id};
        unsigned used=7;
        for (size_t i=0;i<size;++i) {
            if (used+4>sizeof request) return false;
            request[used++]=data[i];
            if (i>=2 && data[i-2]==255 && data[i-1]==255 && data[i]==253)
                request[used++]=253;
        }
        request[5]=used-7+2;
        uint16_t check=crc(request,used);
        request[used++]=uint8_t(check);
        request[used++]=uint8_t(check>>8);
        return port.send(request,used);
    }

public:
    explicit Bus(Port &p):port(p){}
    bool read(uint8_t id,uint8_t reg,uint8_t len,uint32_t &value) {
        if (!id || id>3 || !len || len>4) return false;
        uint8_t req[]={2,reg,0,len,0};
        uint8_t reply[15];
        unsigned n=11+len;
        if (!issue(id,req,sizeof req) || !port.receive(reply,n)) return false;
        if (reply[0]!=255 || reply[1]!=255 || reply[2]!=253 || reply[3] ||
            reply[4]!=id || reply[5]!=len+4 || reply[6] ||
            reply[7]!=0x55 || reply[8] ||
            crc(reply,n-2)!=(reply[n-2]|(uint16_t(reply[n-1])<<8))) return false;
        value=0;
        for (unsigned i=0;i<len;++i) value|=uint32_t(reply[9+i])<<(8*i);
        return true;
    }
    bool prepare() {
        for (unsigned id=1;id<=3;++id) {
            uint32_t v;
            if (!read(id,0,2,v) || v!=1200 ||
                !read(id,10,2,v) || v!=0x300 || // normal drive, position mode
                !read(id,64,1,v) || v!=0 ||
                !read(id,70,1,v) || v ||
                !read(id,146,1,v) || v>=55) return false;
        }
        return true;
    }
    bool torque(bool on) {
        uint8_t e=on?1:0;
        uint8_t p[]={0x83,64,0,1,0,1,e,2,e,3,e};
        if (!issue(254,p,sizeof p)) return false;
        for (unsigned id=1;id<=3;++id) {
            uint32_t v;
            if (!read(id,64,1,v) || v!=e) return false;
        }
        return true;
    }
    bool goal(const int positions[3]) {
        uint8_t p[20]={0x83,116,0,4,0};
        for (int i=0;i<3;++i) {
            if (positions[i]<0 || positions[i]>4095) return false;
            p[5+i*5]=i+1;
            p[6+i*5]=uint8_t(positions[i]);
            p[7+i*5]=uint8_t(positions[i]>>8);
        }
        return issue(254,p,sizeof p);
    }
};
}
