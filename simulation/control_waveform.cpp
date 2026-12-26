// Exercise the production sketch through USB with a cycle-counted PWM slice.
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
enum {OUTPUT, LOW, GPIO_FUNC_PWM, GPIO_FUNC_SIO, clk_sys};
static uint32_t nowMs;
static uint32_t millis(){return nowMs;}
static uint32_t micros(){return 1000*nowMs;}
static unsigned function[12],level[2],phase;
static bool enabled;
static void pinMode(unsigned pin,int mode){
    assert((pin==6 || pin==7 || pin==10 || pin==11) && mode==OUTPUT);
}
static void digitalWrite(unsigned pin,int value){
    assert((pin==6 || pin==7 || pin==10 || pin==11) && value==LOW);
}
static void gpio_set_function(unsigned pin,unsigned mode){
    assert(pin==6 || pin==7);
    function[pin]=mode;
}
static void watchdog_enable(int ms,bool pause){assert(ms==400 && !pause);}
static void watchdog_update(){}
static uint32_t clock_get_hz(int which){assert(which==clk_sys);return 150000000;}
static unsigned pwm_gpio_to_slice_num(unsigned pin){assert(pin==6);return 3;}
struct pwm_config {unsigned div,wrap;};
static pwm_config config;
static pwm_config pwm_get_default_config(){return {1,65535};}
static void pwm_config_set_clkdiv(pwm_config *c,float d){c->div=unsigned(d);}
static void pwm_config_set_wrap(pwm_config *c,uint16_t w){c->wrap=w;}
static void pwm_init(unsigned slice,pwm_config *c,bool run){
    assert(slice==3 && !run && !enabled);
    config=*c;
    phase=0;
}
static void pwm_set_both_levels(unsigned slice,uint16_t a,uint16_t b){
    assert(slice==3);
    level[0]=a;
    level[1]=b;
}
static void pwm_set_enabled(unsigned slice,bool run){assert(slice==3);enabled=run;}
struct Usb {
    bool up=true;
    std::string input,reply;
    void begin(unsigned baud){assert(baud==115200);}
    explicit operator bool()const{return up;}
    bool available(){return !input.empty();}
    int read(){auto byte=input.at(0);input.erase(0,1);return byte;}
    void println(const char *s){reply=s;}
} Serial;
struct Peer {
    std::vector<std::vector<uint8_t>> frames;
    void setTX(int pin){assert(pin==0);}
    void setRX(int pin){assert(pin==1);}
    void begin(unsigned baud){assert(baud==115200);}
    void write(const uint8_t *p,unsigned count){
        assert(count==6);
        frames.emplace_back(p,p+count);
    }
} Serial1;
#define DOMINO_WAVE_HOST
#include "firmware/boards/domino-control/waveform/waveform.ino"

static void issue(std::string command,const char *reply){
    Serial.reply.clear();
    Serial.input=command+"\n";
    do {loop();} while (Serial.available());
    assert(Serial.reply==reply);
}
static void off(){
    assert(!enabled && function[6]==GPIO_FUNC_SIO && function[7]==GPIO_FUNC_SIO);
}
static void capture(unsigned periodUs,unsigned highA,unsigned highB,unsigned extraSamplesA=0){
    unsigned highs[2]={},edges=0;
    bool previous=false;
    for (unsigned i=0;i<periodUs*3;++i) {
        for(unsigned j=0;j<2;++j){
            bool output=enabled && function[6+j]==GPIO_FUNC_PWM && phase/config.div<level[j];
            highs[j]+=output;
            if (!j) {
                if (output && !previous) {assert(i==edges*periodUs);++edges;}
                previous=output;
            }
        }
        phase=(phase+150)%((config.wrap+1)*config.div);
    }
    assert(highs[0]==3*highA+extraSamplesA && highs[1]==3*highB);
    assert(edges==(highA==0 ? 0u : highA==periodUs ? 1u : 3u));
}
int main(){
    nowMs=UINT32_MAX-300;
    setup();
    off();
    issue("wave 1000 250 750 1000\r","running");
    capture(1000,250,750);
    for (int i=1;i<=1000;++i){
        ++nowMs;
        loop();
        assert(enabled==(i<1000));
        if(i==800)issue("status","running");
    }
    off();
    assert(Serial1.frames.size()==4);
    for(unsigned i=0;i<4;++i){
        auto &f=Serial1.frames[i];
        assert(domino_valid(f.data()) && f[4]==i);
    }
    issue("wave 50 500 250 5000","running");
    // 150 MHz / 46 / 65217 is just over 50 Hz.
    // 32609 high ticks * 46 cycles = 1500014 cycles. With 1 us sampling,
    // the first pulse includes one extra sample, then 18 cycles drift per period.
    capture(20000,10000,5000,1);
    issue("wave 20000 800 200 1","running");
    capture(50,40,10);
    issue("off","off");
    off();
    for (std::string bad:{"wave 49 1 2 3","wave 20001 2 3 4","wave 50 1001 0 20",
          "wave 50 0 -1 3","wave 100 0 2 0","wave 1000 0 1 5001","wave 1e3 8 9 5",
          "wave 1000 9 9 1 extra","wave 10\r00 500 500 100","arm","pose","wave 1000"}){
        issue("wave 1000 0 1000 50","running");
        capture(1000,0,1000);
        issue(bad,"invalid");
        off();
    }
    issue(std::string(96,'0')+"wave 1000 500 500 100","invalid");
    off();
    issue("wave 1000 1000 0 100","running");
    Serial.input="wave 1000 ";
    loop();
    Serial.up=false;
    nowMs+=250;
    loop();
    off();
    assert(Serial1.frames.size()==5);
    Serial.up=true;
    issue("500 500 200","invalid");
    off();
    issue("wave 1000 750 250 100","running");
    capture(1000,750,250);
    issue("off","off");
    off();
    puts("Pico2-waveform capture=25,75 motor=off reject=invalid heartbeat=5 expiry=pass disconnect=pass");
}
