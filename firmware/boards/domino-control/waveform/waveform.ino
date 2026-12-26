// Dedicated Pico 2 user image. GP6 and GP7 share one PWM counter.
#ifndef DOMINO_WAVE_HOST
#include "hardware/pwm.h"
#include "hardware/clocks.h"
#include "hardware/watchdog.h"
#endif
#include <cstring>
#include <initializer_list>
#include "firmware/boards/rp2350/user.h"
extern "C" {
#include "platform/communication/heartbeat.c"
}

constexpr unsigned pwmA=6, pwmB=7, directionPin=10, railPin=11;
static unsigned sliceId;
static uint32_t startedAt, durationMs, beatAt;
static uint8_t bootTag, sequenceNumber;
static char line[48];
static unsigned usedBytes;
static bool badLine, carriage;

static void outputsOff() {
    digitalWrite(pwmA,LOW);
    digitalWrite(pwmB,LOW);
    gpio_set_function(pwmA,GPIO_FUNC_SIO);
    gpio_set_function(pwmB,GPIO_FUNC_SIO);
    pwm_set_enabled(sliceId,false);
    durationMs=0;
}

static bool field(const char *&s, uint32_t limit, uint32_t &result) {
    if (*s!=' ') return false;
    ++s;
    if (*s<'0' || *s>'9') return false;
    result=0;
    while (*s>='0' && *s<='9') {
        result=result*10+(*s++-'0');
        if (result>limit) return false;
    }
    return true;
}

static bool startWave() {
    if (strncmp(line,"wave ",5)) return false;
    const char *p=line+4;
    uint32_t hz,a,b,ms;
    if (!field(p,20000,hz) || hz<50 || !field(p,1000,a) ||
        !field(p,1000,b) || !field(p,5000,ms) || !ms || *p) return false;
    // Use an integer divider to avoid fractional jitter. TOP+1 must fit
    // in a compare register so a duty of 1000 produces constant high.
    const uint32_t clockHz=clock_get_hz(clk_sys);
    const uint32_t range=hz*65535u;
    const uint32_t div=clockHz/range+(clockHz%range!=0);
    if (div<1 || div>255) return false;
    const uint32_t ticks=(clockHz+hz*div/2)/(hz*div);
    if (ticks<1000 || ticks>65535) return false;
    pwm_config config=pwm_get_default_config();
    pwm_config_set_clkdiv(&config,float(div));
    pwm_config_set_wrap(&config,ticks-1);
    pwm_init(sliceId,&config,false);
    pwm_set_both_levels(sliceId,(ticks*a+500)/1000,(ticks*b+500)/1000);
    startedAt=millis();
    durationMs=ms;
    gpio_set_function(pwmA,GPIO_FUNC_PWM);
    gpio_set_function(pwmB,GPIO_FUNC_PWM);
    pwm_set_enabled(sliceId,true);
    return true;
}

static void request() {
    line[usedBytes]=0;
    if (!badLine && !strcmp(line,"status")) {
        Serial.println(durationMs ? "running" : "off");
    } else {
        outputsOff();
        if (!badLine && !strcmp(line,"off")) Serial.println("off");
        else if (!badLine && startWave()) Serial.println("running");
        else Serial.println("invalid");
    }
    badLine=carriage=false;
    usedBytes=0;
}

void setup() {
    for (unsigned pin : {railPin,directionPin,pwmA,pwmB}) {
        pinMode(pin,OUTPUT);
        digitalWrite(pin,LOW);
    }
    sliceId=pwm_gpio_to_slice_num(pwmA);
    outputsOff();
    Serial.begin(115200);
    Serial1.setTX(PICO_TX);
    Serial1.setRX(PICO_RX);
    Serial1.begin(115200);
    bootTag=uint8_t(micros());
    beatAt=millis();
    watchdog_enable(400,false);
}

void loop() {
    watchdog_update();
    const uint32_t now=millis();
    if (durationMs && uint32_t(now-startedAt)>=durationMs) outputsOff();
    if (uint32_t(now-beatAt)>=250) {
        uint8_t packet[6];
        domino_encode(packet,bootTag,sequenceNumber++);
        Serial1.write(packet,sizeof packet);
        beatAt=now;
    }
    if (!Serial) {
        if (durationMs) outputsOff();
        usedBytes=0;
        badLine=carriage=false;
        for (int n=0;n<64 && Serial.available();++n) Serial.read();
        return;
    }
    for (int n=0;n<64 && Serial.available();++n) {
        int ch=Serial.read();
        if (ch=='\n') { request(); break; }
        if (carriage || usedBytes==sizeof(line)-1 || ch>126 || (ch<32 && ch!='\r')) {
            badLine=true;
            outputsOff();
        } else if (ch=='\r') carriage=true;
        else line[usedBytes++]=char(ch);
    }
}
