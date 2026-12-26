#pragma once
#include <string>
#include <map>
using String=std::string;
enum { HTTP_GET=1 };
struct WebServer {
    explicit WebServer(int p){assert(p==80);}
    bool started=false;
    std::string request,body;
    std::map<std::string,void (*)()> handlers;
    void begin(){ started=true; }
    void on(const char *path,int verb,void (*handler)()){
        assert(verb==HTTP_GET);
        handlers[path]=handler;
    }
    void send(int code,const char *,const String &data) {
        assert(code==200);
        body=data;
    }
    void handleClient(){
        assert(started);
        if (request.empty()) return;
        handlers.at(request)();
        request.clear();
    }
};
