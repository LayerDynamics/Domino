#pragma once
#include <cassert>
#include <cstring>
enum { WIFI_AP=2 };
static struct {
    void mode(int m) { assert(m==WIFI_AP); }
    bool softAP(const char *name,const char *key) {
        assert(strncmp(name,"Domino-",7)==0 && strlen(key)==24);
        return true;
    }
    const char *softAPIP(){return "192.0.2.1";}
} WiFi;
