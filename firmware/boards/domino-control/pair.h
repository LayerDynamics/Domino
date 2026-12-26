#pragma once
#include "../esp32/service.h"
#include "../rp2350/user.h"
typedef struct {int service,user_pin;} domino_link;
static const domino_link bench_uart[]={{C6_TX,PICO_RX},{C6_RX,PICO_TX},{C6_RTS,PICO_CTS},{C6_CTS,PICO_RTS}};
