#include "../../sdk/c/pin.h"
#include <stdio.h>
int main(void) {
    for (;;) {
        int before=domino_pin('?');
        if(before<0||domino_pin(before?'0':'1')<0)return 2;
        printf("pin=%d\n",domino_pin('?'));
        fflush(stdout);
        sleep(1);
    }
}
