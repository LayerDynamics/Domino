#include "../../sdk/c/domino.h"
static uint8_t check(const uint8_t *p){
    uint8_t c=0;
    for(int i=0;i<5;i++){
        c^=p[i];
        for(int bit=0;bit<8;bit++) c=(uint8_t)((c<<1)^((c&128)?7:0));
    }
    return c;
}
void domino_encode(uint8_t *p,uint8_t boot,uint8_t sequence){
    p[0]='D';p[1]='M';p[2]=1;p[3]=boot;p[4]=sequence;p[5]=check(p);
}
bool domino_valid(const uint8_t *p){
    return p[0]=='D' && p[1]=='M' && p[2]==1 && p[5]==check(p);
}
