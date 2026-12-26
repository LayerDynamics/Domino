// Pico 2, native USB control only. Peer heartbeats never grant actuation.
#include "p4.hpp"
#include "xl330.hpp"
#ifndef DOMINO_P4_HOST_TEST
#include "hardware/watchdog.h"
#endif
#include <cerrno>
#include <cstdlib>
extern "C" {
#include "platform/communication/heartbeat.c"
}
#include "firmware/boards/rp2350/user.h"

constexpr int dirPin=10, enablePin=11, faultPin=12, homePin=13;
// No calibration or authorization persists after reset. Calibration is a
// local USB-only operation. Never derive neutral from an arbitrary pose.
static int neutral[3]={-1,-1,-1}, orientation[3]={0,0,0};
static p4::Feedback lastSample{};
// U3 gates the relay directly. Latch even a short FAULT_N assertion so a
// returning high input cannot re-enable the relay before a new arm command.
static volatile bool faultLatched=false;
static void carrierTrip() {
    faultLatched=true;
    digitalWrite(dirPin,LOW);
    digitalWrite(enablePin,LOW);
}
static bool carrierHealthy() {
    return !faultLatched && digitalRead(faultPin);
}
struct HalfDuplex {
    bool send(const uint8_t *p, size_t n) {
        // Do not overwrite a falling-edge ISR's DIR shutdown.
        noInterrupts();
        bool transmit=carrierHealthy();
        if (transmit) digitalWrite(dirPin,HIGH);
        interrupts();
        if (!transmit || !carrierHealthy()) {
            digitalWrite(dirPin,LOW);
            return false;
        }
        size_t sent=Serial2.write(p,n);
        Serial2.flush();
        digitalWrite(dirPin,LOW);
        return sent==n;
    }
    bool receive(uint8_t *p,unsigned n) {
        uint32_t started=micros();
        unsigned used=0;
        while (used<n && micros()-started<6000) {
            if (!carrierHealthy()) return false;
            if (Serial2.available()) p[used++]=Serial2.read();
        }
        return used==n;
    }
};
static HalfDuplex port;
static xl330::Bus<HalfDuplex> bus(port);
static p4::Controller ctl;
static p4::Joints reference;
static uint32_t previous,heartbeat;
static uint8_t tag,seq;
static unsigned temperatureIndex;
static bool powered;
static char input[96];
static unsigned used;
static bool discard;

static void shutdownRail() {
    digitalWrite(dirPin,LOW);
    digitalWrite(enablePin,LOW);
    powered=false;
    if (ctl.state()==p4::Fault::ok) ctl.stop(p4::Fault::carrier);
}

static p4::Feedback sample() {
    p4::Feedback f{{},millis(),true,true};
    uint32_t v;
    for (int k=0;k<3;++k) {
        if (!bus.read(k+1,132,4,v) || v>4095) {
            f.online=false;
            break;
        }
        f.sensed.deg[k]=reference.deg[k]+orientation[k]*(int(v)-neutral[k])*360./4096.;
    }
    if (f.online && (!bus.read(1+(temperatureIndex++%3),146,1,v) || v>=55))
        f.healthy=false;
    if (!carrierHealthy()) f.healthy=false;
    lastSample=f;
    return f;
}

static bool sendGoal() {
    int raw[3];
    for (int i=0;i<3;++i) raw[i]=neutral[i]+orientation[i]*
        lround((ctl.command().deg[i]-reference.deg[i])*4096./360.);
    return bus.goal(raw);
}

static bool armRail() {
    if (powered || !digitalRead(faultPin)) return false;
    for (int i=0;i<3;++i)
        if (neutral[i]<800 || neutral[i]>3295 ||
            (orientation[i]!=1 && orientation[i]!=-1)) return false;
    for (int n=0; n<64 && Serial2.available(); ++n) Serial2.read();
    if (Serial2.available()) return false;
    noInterrupts();
    faultLatched=!digitalRead(faultPin);
    if (!faultLatched) digitalWrite(enablePin,HIGH);
    interrupts();
    if (!carrierHealthy()) { shutdownRail(); return false; }
    delay(150);
    watchdog_update();
    bool ok=bus.prepare();
    auto f=ok ? sample() : p4::Feedback{};
    if (!ok || !ctl.arm(f,millis()) || !sendGoal() || !bus.torque(true)) {
        shutdownRail();
        return false;
    }
    previous=millis();
    powered=true;
    return true;
}

static bool number(char *&p, long long low, long long high, int64_t &out) {
    if (*p!=' ') return false;
    ++p;
    if (*p!='-' && (*p<'0' || *p>'9')) return false;
    char *end;
    errno=0;
    long long val=strtoll(p,&end,10);
    if (errno || end==p || val<low || val>high) return false;
    p=end;
    out=val;
    return true;
}

static bool calibrate(char *p) {
    int64_t values[6];
    if (powered) return false;
    for (int i=0;i<3;++i) if (!number(p,800,3295,values[i])) return false;
    for (int i=3;i<6;++i) if (!number(p,-1,1,values[i]) || !values[i]) return false;
    if (*p) return false;
    for (int i=0;i<3;++i) {
        neutral[i]=int(values[i]);
        orientation[i]=int(values[i+3]);
    }
    return true;
}

static bool poseRequest(char *p) {
    int64_t id, sent, y, z, yaw;
    return powered && number(p,1,UINT32_MAX,id) && number(p,0,UINT32_MAX,sent)
        && number(p,-20,20,y) && number(p,48,100,z) && number(p,-12,12,yaw)
        && !*p && ctl.request(id,sent,millis(),{double(y),double(z),double(yaw)});
}

static void command() {
    if (!strcmp(input,"stop")) {
        ctl.stop();
        shutdownRail();
        Serial.println("off");
    } else if (!strcmp(input,"status")) {
        Serial.printf("ms=%lu state=%u powered=%d moving=%d home=%d sample=%lu valid=%d angles=%.2f,%.2f,%.2f\n",
            (unsigned long)millis(),unsigned(ctl.state()),powered,ctl.busy(),!digitalRead(homePin),
            (unsigned long)lastSample.sampled,
            powered && lastSample.online && lastSample.healthy && millis()-lastSample.sampled<=100,
            lastSample.sensed.deg[0],lastSample.sensed.deg[1],lastSample.sensed.deg[2]);
    } else if (!strncmp(input,"calibrate ",10)) {
        Serial.println(calibrate(input+9) ? "calibrated" : "denied");
    } else if (!strcmp(input,"arm")) {
        Serial.println(armRail() ? "armed" : "denied");
    } else if (!strncmp(input,"pose ",5)) {
        Serial.println(poseRequest(input+4)?"accepted":"rejected");
    } else Serial.println("invalid");
}

void setup() {
    pinMode(enablePin,OUTPUT);
    pinMode(dirPin,OUTPUT);
    shutdownRail();
    pinMode(faultPin,INPUT_PULLDOWN); // open connector inhibits power
    pinMode(homePin,INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(faultPin),carrierTrip,FALLING);
    Serial.begin(115200);
    Serial1.setTX(PICO_TX); Serial1.setRX(PICO_RX); Serial1.begin(115200);
    Serial2.setTX(8); Serial2.setRX(9); Serial2.begin(57600);
    p4::inverse({0,100,0},reference);
    tag=uint8_t(micros());
    watchdog_enable(400,true);
}

void loop() {
    watchdog_update();
    if (powered && (!carrierHealthy() || !Serial)) shutdownRail();
    if (millis()-heartbeat>=250) {
        uint8_t frame[6];
        domino_encode(frame,tag,seq++);
        Serial1.write(frame,6);
        heartbeat=millis();
    }
    for (int n=0;n<32 && Serial.available();++n) {
        char ch=Serial.read();
        if (ch=='\n') {
            input[used]=0;
            if (!discard) command();
            used=0;
            discard=false;
        } else if (ch!='\r') {
            if (used>=sizeof(input)-1 || ch<32 || ch>126) discard=true;
            else input[used++]=ch;
        }
    }
    if (powered && !carrierHealthy()) shutdownRail();
    if (powered && millis()-previous>=40) {
        previous=millis();
        auto f=sample();
        if (!ctl.tick(f,millis()) || !sendGoal()) shutdownRail();
    }
}
