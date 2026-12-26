#include <assert.h>
#include <string.h>
#include "../firmware/domino-rt/service.h"
#include "../firmware/boards/domino-control/pair.h"
#include "../firmware/bootloader/target.h"
#include "../sdk/c/domino.h"
static int calls;
static uint8_t packet[6];
static bool read_frame(void *ctx,uint8_t *out){
    if(!ctx)return false;
    memcpy(out,ctx,6);
    return true;
}
static void network(void *ctx){(void)ctx;calls++;}
int main(void){
    domino_peer peer={0};
    domino_hal hal={NULL,read_frame,network};
    domino_tick(&peer,hal,10);
    assert(!peer.online && calls==1);
    hal.context=packet;
    domino_encode(packet,7,255);
    domino_tick(&peer,hal,100);
    assert(peer.online);
    domino_encode(packet,7,0);
    domino_tick(&peer,hal,200);
    domino_tick(&peer,hal,300);
    assert(peer.last_ms==200);
    packet[3]^=1;
    domino_tick(&peer,hal,500);
    assert(peer.boot==7);
    hal.context=NULL;
    domino_tick(&peer,hal,1700);
    assert(!peer.online && calls==6);
    hal.context=packet;
    domino_encode(packet,8,0);
    domino_tick(&peer,hal,1800);
    assert(peer.online && calls==7 && peer.boot==8);
    assert(bench_uart[0].user_pin==1 && bench_uart[1].service==19);
    assert(!can_program(USER_MCU,SERVICE_MCU,true));
    assert(!can_program(USER_MCU,USER_MCU,false));
    assert(can_program(USER_MCU,USER_MCU,true));
    peer=(domino_peer){0};
    domino_tick(&peer,hal,0);
    domino_tick(&peer,hal,1500);
    assert(!peer.online);
}
