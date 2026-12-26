#pragma once
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
// Linux sandbox capability. Send '?', '0' or '1'. Negative means refused.
static inline int domino_pin(char command) {
    struct sockaddr_un addr = {0};
    addr.sun_family = AF_UNIX;
    const char path[] = "/pin/io";
    for (unsigned i=0; i<sizeof(path); i++) addr.sun_path[i]=path[i];
    int fd=socket(AF_UNIX,SOCK_STREAM,0);
    if (fd<0) return -1;
    char reply='!';
    if (connect(fd,(struct sockaddr*)&addr,sizeof(addr))==0 &&
        send(fd,&command,1,MSG_NOSIGNAL)==1 && read(fd,&reply,1)==1 &&
        (reply=='0'||reply=='1')) {
        close(fd);
        return reply-'0';
    }
    close(fd);
    return -1;
}
