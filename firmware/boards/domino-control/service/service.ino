// ESP32-C6 DevKitC, native USB CDC enabled. Read-only presence monitor.
// The AP credential is generated per boot and shown only via native USB.
#include <WiFi.h>
#include <WebServer.h>
#include <esp_random.h>
extern "C" {
#include "platform/communication/heartbeat.c"
#include "firmware/domino-rt/service.c"
}
#include "firmware/boards/esp32/service.h"

static WebServer web(80);
static domino_peer peer{};
static char ssid[32], password[25];
static uint32_t bootId, count, previous, missed;
static bool apReady;

static bool receive(void *, uint8_t *out) {
    static uint8_t window[6]{};
    for (unsigned i = 0; i < 24 && Serial1.available(); ++i) {
        memmove(window, window + 1, 5);
        window[5] = Serial1.read();
        if (domino_valid(window)) {
            memcpy(out, window, 6);
            return true;
        }
    }
    return false;
}

static String statusJson() {
    char line[240];
    snprintf(line,sizeof line,
        "{\"boot\":%lu,\"count\":%lu,\"missed\":%lu,\"peer\":%s,\"peer_boot\":%u,\"peer_seq\":%u}",
        (unsigned long)bootId, (unsigned long)count, (unsigned long)missed,
        peer.online ? "true" : "false", unsigned(peer.boot), unsigned(peer.sequence));
    return String(line);
}

static void service(void *) {
    if (apReady) web.handleClient();
}

void setup() {
    Serial.begin(115200);
    Serial0.begin(115200, SERIAL_8N1, 23, 22); // IDC pins 4/3
    Serial1.begin(115200, SERIAL_8N1, C6_RX, C6_TX);
    WiFi.mode(WIFI_AP);
    bootId = esp_random();
    snprintf(ssid, sizeof ssid, "Domino-%08lx", (unsigned long)bootId);
    for (int i=0; i<24; ++i) password[i]="0123456789abcdef"[esp_random() & 15];
    apReady = WiFi.softAP(ssid,password);
    if (apReady) {
        web.on("/", HTTP_GET, []() {
            web.send(200,"text/html",
             "<meta name=viewport content='width=device-width'><title>Domino Control</title>"
             "<h1>Domino Control</h1><pre id=out></pre><script>"
             "async function refresh(){try{let r=await fetch('/status',{cache:'no-store'});"
             "out.textContent=JSON.stringify(await r.json(),null,2)}catch(e){out.textContent='Disconnected'}}"
             "refresh();setInterval(refresh,500)</script>");
        });
        web.on("/status", HTTP_GET, [](){web.send(200,"application/json",statusJson());});
        web.begin();
    }
    previous = millis();
}

void loop() {
    uint32_t now=millis(), elapsed=now-previous;
    if (elapsed >= 100) {
        ++count;
        missed += elapsed/100 - 1;
        previous += (elapsed/100)*100;
    }
    domino_tick(&peer, {nullptr,receive,service}, now);
    if (Serial && Serial.available()) {
        int command = Serial.read();
        if (command=='?') Serial.println(statusJson());
        if (command=='w' && apReady) {
            Serial.printf("SSID %s password %s http://",ssid,password);
            Serial.println(WiFi.softAPIP());
        }
    }
    if (Serial0.available() && Serial0.read()=='?') Serial0.println(statusJson());
    delay(1);
}
