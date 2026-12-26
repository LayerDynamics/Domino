// Exercise the same C6 setup and loop handlers as the firmware. Local API
// substitutes model the endpoints only. This does not emulate a Wi-Fi radio.
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <string>
enum { SERIAL_8N1=1 };
struct Port {
    std::deque<uint8_t> rx;
    std::string tx;
    int txPin=-1,rxPin=-1;
    operator bool() const { return true; }
    void begin(int baud, int frame=SERIAL_8N1,int r=-1,int t=-1) {
        assert(baud==115200 && frame==SERIAL_8N1);
        rxPin=r;
        txPin=t;
    }
    int available(){return int(rx.size());}
    int read(){assert(!rx.empty());int c=rx.front();rx.pop_front();return c;}
    void println(const std::string &s){tx+=s+"\r\n";}
    template<typename... Args> void printf(const char *format,Args...args){
        char buffer[256];
        snprintf(buffer,sizeof buffer,format,args...);
        tx+=buffer;
    }
} Serial, Serial0, Serial1;
static uint32_t now=0xffffff00;
static uint32_t millis(){return now;}
static void delay(uint32_t n){now+=n;}

#include "../firmware/boards/domino-control/service/service.ino"

static void heartbeat(uint8_t id, uint8_t sequence, bool corrupt=false) {
    uint8_t frame[6];
    domino_encode(frame,id,sequence);
    if (corrupt) frame[5]^=0x80;
    Serial1.rx.insert(Serial1.rx.end(),frame,frame+6);
    loop();
}
#include <chrono>
#include <poll.h>
#include <unistd.h>

// Bridge only the missing C6 and motion heartbeat to a real System client.
static int bridge(bool unplug){
    using Clock = std::chrono::steady_clock;
    const auto start = Clock::now();
    unsigned tick=0;
    pollfd input{STDIN_FILENO, POLLIN, 0};
    while (tick<15000) {
        const int ready=poll(&input,1,1);
        if (ready<0) return 2;
        const auto elapsed=std::chrono::duration_cast<std::chrono::milliseconds>(
            Clock::now()-start).count();
        while (tick<elapsed) {
            if (tick%250==0 && (!unplug || tick<500)) heartbeat(5,tick/250);
            else loop();
            ++tick;
        }
        if (ready) {
            uint8_t c;
            if (read(STDIN_FILENO,&c,1)!=1) return 0;
            Serial0.rx.push_back(c);
            loop();
            ++tick;
            std::fputs(Serial0.tx.c_str(),stdout);
            std::fflush(stdout);
            Serial0.tx.clear();
        }
    }
    return 3;
}
int main(int argc, char** argv){
    setup();
    if (argc==2) return bridge(std::string(argv[1])=="unplug");
    assert(Serial0.txPin==22 && Serial0.rxPin==23);
    assert(Serial1.txPin==18 && Serial1.rxPin==19);
    assert(web.started && !peer.online);
    Serial1.rx.push_back('D');
    heartbeat(5,10,true);
    assert(!peer.online);
    heartbeat(5,10);
    assert(peer.online && peer.sequence==10);
    uint32_t saved=peer.last_ms;
    for (int i=0;i<1499;++i) heartbeat(5,10); // replay cannot extend liveness
    assert(peer.online && peer.last_ms==saved);
    loop();
    assert(!peer.online);
    web.request="/status";
    Serial0.rx.push_back('?');
    loop();
    assert(count==15 && !missed && Serial0.tx==web.body+"\r\n");
    assert(Serial0.tx.find("\"peer\":false")!=std::string::npos);
    Serial1.rx.insert(Serial1.rx.end(),2000,0xff);
    loop();
    assert(Serial1.rx.size()==1976);
    while (Serial1.available()) loop();
    heartbeat(6,255);
    heartbeat(6,0);
    assert(peer.online && peer.boot==6 && !peer.sequence);
    delay(350);
    loop();
    assert(missed>=2);
    web.request="/status";
    Serial.rx.push_back('?');
    loop();
    assert(Serial.tx==web.body+"\r\n");
    assert(web.body.find(password)==std::string::npos);
    std::printf("Control-boards unplug=%sreconnected=%s\n",Serial0.tx.c_str(),web.body.c_str());
}
