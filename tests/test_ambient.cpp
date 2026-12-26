#include "../firmware/drivers/veml7700.hpp"
#include <cassert>
#include <vector>
struct WireMock {
    std::vector<int> tx, writes;
    int nack=0, size=2, index=0, config=0, raw=340;
    void beginTransmission(uint8_t a){assert(a==16);tx.clear();}
    int write(uint8_t b){tx.push_back(b);return 1;}
    int endTransmission(bool stop){
        if(stop){
            assert(tx.size()==3 && !tx[1] && !tx[2]);
            writes.push_back(tx[0]);
        }else assert(tx.size()==1);
        return nack;
    }
    int requestFrom(uint8_t a,uint8_t n){assert(a==16 && n==2);index=0;return size;}
    int read(){return ((tx[0]==4?raw:config)>>(8*index++))&255;}
};
int main(){
    WireMock w;
    domino::Ambient<WireMock> light(w);
    uint16_t v=0;
    assert(!light.sample(500,v));
    assert(light.begin(0xfffffff0));
    assert((w.writes==std::vector<int>{3,0}));
    assert(!light.sample(100,v));
    assert(light.sample(300,v) && v==340);
    w.size=1;assert(!light.sample(500,v));
    w.size=2;w.raw=65535;assert(!light.sample(900,v) && v==340);
    w.config=1;assert(!light.begin(0));
    w.nack=1;assert(!light.begin(0));
}
