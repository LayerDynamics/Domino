// Execute the actual Pico 2 sketch against a CPU model of its USB, discrete
// carrier signals and three half-duplex XL330 register files. No device I/O.
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <deque>
#include <string>
#include <vector>

enum { LOW=0, HIGH=1, OUTPUT, INPUT_PULLDOWN, INPUT_PULLUP };
static bool pins[32];
enum { FALLING=2 };
static void (*interruptHandler)()=nullptr;
static int digitalPinToInterrupt(int pin){return pin;}
static void attachInterrupt(int pin,void (*fn)(),int mode){
    assert(pin==12 && mode==FALLING);
    interruptHandler=fn;
}
static void noInterrupts(){}
static void interrupts(){}
static uint32_t clockUs;
static bool wireLost, corrupt, hot, jammed;
static unsigned reads, writes, heartbeats;
struct Shaft {
    double ticks=2048;
    int target=2048;
    bool torque=false;
} motors[3];

static void advance(uint32_t us) {
    clockUs+=us;
    for (auto &s:motors) {
        if (!s.torque || !pins[11] || jammed) continue;
        double d=s.target-s.ticks;
        double speed=std::min(260.,std::abs(d)*20.);
        s.ticks+=std::copysign(std::min(std::abs(d),speed*us/1e6),d);
    }
}
static uint32_t millis(){return clockUs/1000;}
static uint32_t micros(){advance(1);return clockUs;}
static void delay(unsigned ms){advance(1000*ms);}
static void watchdog_enable(int,bool){}
static void watchdog_update(){}
static void pinMode(int,int){}
static bool digitalRead(int p){return pins[p];}
static void digitalWrite(int p,int v){
    pins[p]=v;
    if (p==11 && !v) for (auto &s:motors) s.torque=false;
}

// Independent polynomial division for wire-level checks.
static uint16_t remainder16(const uint8_t *data, size_t n) {
    unsigned c=0;
    for (size_t i=0;i<n*8;++i) {
        unsigned bit=(data[i/8]>>(7-i%8)) & 1;
        c=(c<<1)^((bit^(c>>15))?0x8005:0);
        c &= 0xffff;
    }
    return c;
}
struct Console {
    std::string text,answer;
    bool connected=true;
    operator bool() const{return connected;}
    void begin(int){}
    int available(){return int(text.size());}
    int read(){int c=text.front();text.erase(0,1);return c;}
    void println(const char *s){answer=s;}
    template<class... Args> void printf(const char *format,Args... args) {
        char line[256];
        snprintf(line,sizeof line,format,args...);
        answer=line;
    }
} Serial;

struct Peer {
    void setTX(int p){assert(p==0);}
    void setRX(int p){assert(p==1);}
    void begin(int b){assert(b==115200);}
    void write(uint8_t *p,size_t n){assert(n==6 && p[0]=='D' && p[1]=='M');++heartbeats;}
} Serial1;

struct VirtualBus {
    std::deque<uint8_t> rx;
    void begin(int b){assert(b==57600);}
    void setTX(int p){assert(p==8);}
    void setRX(int p){assert(p==9);}
    int available(){return int(rx.size());}
    int read(){assert(!pins[10] && !rx.empty());advance(174);int b=rx.front();rx.pop_front();return b;}
    void flush(){}
    size_t write(const uint8_t *p,size_t n) {
        assert(pins[10] && pins[11] && n>=10);
        assert(p[0]==255 && p[1]==255 && p[2]==253 && !p[3]);
        assert((p[5]|(p[6]<<8))==int(n-7));
        assert((p[n-2]|(p[n-1]<<8))==remainder16(p,n-2));
        advance(unsigned(n*174));
        if (wireLost) return n;
        if (p[7]==0x83) {
            ++writes;
            assert(p[4]==254 && !p[9] && !p[11]);
            for (int i=0;i<3;++i) {
                auto &m=motors[i];
                int k=12+i*(1+p[10]);
                assert(p[k]==i+1);
                if (p[8]==64) {
                    assert(p[10]==1);
                    m.torque=p[k+1];
                } else {
                    assert(p[8]==116 && p[10]==4 && !p[k+3] && !p[k+4]);
                    m.target=p[k+1]+256*p[k+2];
                    assert(m.target<=4095);
                }
            }
            return n;
        }
        assert(p[7]==2 && p[4]>=1 && p[4]<=3 && n==14);
        ++reads;
        auto &m=motors[p[4]-1];
        unsigned value=0;
        switch (p[8]) {
            case 0: value=1200;break;
            case 10:value=0x300;break;
            case 64:value=m.torque;break;
            case 70:value=0;break;
            case 132:value=unsigned(std::lround(m.ticks));break;
            case 146:value=hot?62:26;break;
            default:assert(false);
        }
        advance(500);
        std::vector<uint8_t> reply{255,255,253,0,p[4],uint8_t(4+p[10]),0,0x55,0};
        for (unsigned j=0;j<p[10];++j) reply.push_back(uint8_t(value>>(8*j)));
        auto crc=remainder16(reply.data(),reply.size());
        reply.push_back(uint8_t(crc));
        reply.push_back(uint8_t((crc>>8)^corrupt));
        rx.insert(rx.end(),reply.begin(),reply.end());
        return n;
    }
} Serial2;

#define DOMINO_P4_HOST_TEST
#include "../firmware/boards/domino-control/motion/motion.ino"

static void issue(std::string line,const char *expect) {
    Serial.answer.clear();
    Serial.text=line+"\n";
    while (Serial.available()) loop();
    if (Serial.answer!=expect) {
        fprintf(stderr,"unexpected reply to %s: %s\n",line.c_str(),Serial.answer.c_str());
        assert(false);
    }
}
static void cycle(){advance(1000);loop();}
int main(){
    pins[12]=pins[13]=true;
    setup();
    issue("arm","denied");
    assert(!pins[11]);
    issue("calibrate 2048 2048 2048 1 -1 0","denied");
    issue("calibrate 2048 2048 2048 1 -1 1","calibrated");
    corrupt=true;
    issue("arm","denied");
    assert(!pins[11]);
    corrupt=false;
    issue("arm","armed");
    issue("pose 1 0 -20 80 12","rejected");
    issue("pose 1 "+std::to_string(millis())+" -20 80 12","accepted");
    assert(ctl.busy());
    for (int i=0;i<12000 && ctl.busy();++i) cycle();
    assert(!ctl.busy() && pins[11]);
    p4::Pose actual{};
    assert(p4::forward(lastSample.sensed,actual));
    assert(std::abs(actual.y+20)<.3 && std::abs(actual.z-80)<.3 && std::abs(actual.yaw-12)<.15);
    issue("pose 1 "+std::to_string(millis())+" 0 100 0","rejected");
    issue("pose 2 "+std::to_string(millis())+" 0 100 0","accepted");
    jammed=true;
    for (int i=0;i<3000 && powered;++i) cycle();
    assert(!pins[11] && ctl.state()==p4::Fault::lag);
    jammed=false;
    for (auto &m:motors)m=Shaft{}; // bench re-centering under support
    issue("arm","armed");
    wireLost=true;
    for (int i=0;i<200 && powered;++i)cycle();
    assert(!pins[11] && ctl.state()==p4::Fault::feedback);
    wireLost=false;
    issue("arm","armed");
    hot=true;
    for (int i=0;i<200 && powered;++i)cycle();
    assert(!pins[11] && ctl.state()==p4::Fault::carrier);
    hot=false;
    issue("arm","armed");
    pins[12]=false;
    interruptHandler();
    pins[12]=true; // a short pulse between ticks must not restart power
    assert(!pins[11]);
    cycle();
    assert(!powered);
    issue("arm","armed");
    pins[12]=false;
    cycle();
    assert(!pins[11]);
    assert(heartbeats>=10);
    printf("Control-boards USB pose y=%.2f z=%.2f yaw=%.2f reads=%u writes=%u heartbeats=%u\n",actual.y,actual.z,actual.yaw,reads,writes,heartbeats);
    puts("faults_rejected=uncalibrated,corrupt,stale,replay,jam,disconnected,temperature,pulse,carrier");
}
