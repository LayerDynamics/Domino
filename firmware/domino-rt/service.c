#include "service.h"
#include "../../sdk/c/domino.h"
void domino_tick(domino_peer *peer,domino_hal io,uint32_t now_ms){
    uint8_t frame[6];
    io.service_network(io.context);
    if(peer->online && now_ms-peer->last_ms>=1500)peer->online=false;
    if(!io.receive(io.context,frame)||!domino_valid(frame))return;
    if(peer->boot==frame[3] && peer->seen){
        uint8_t delta=(uint8_t)(frame[4]-peer->sequence);
        if(!delta || (peer->online && delta>=128))return;
    }
    *peer=(domino_peer){now_ms,frame[3],frame[4],true,true};
}
