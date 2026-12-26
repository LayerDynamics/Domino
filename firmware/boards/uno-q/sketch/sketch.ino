#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include <atomic>
#ifdef DOMINO_VEML7700
#include <Wire.h>
#include <veml7700.hpp>
static domino::Ambient<TwoWire> ambient(Wire1);
#endif
static std::atomic<int> lightSample{65535};

int ambientCounts(int request) {
  return request == 0 ? lightSample.exchange(65535) : 65535;
}

Arduino_LED_Matrix matrix;
static std::atomic<int> mood{1}, rendered{0};
static std::atomic<bool> pending{false};
static uint8_t pixels[8][13];

int attend(int sequence) {
  if (sequence <= 0) return 0;
  pending.store(true);
  return sequence;
}

// 0 reads last submitted frame. 1 calm, 2 curious, 3 playful, 4 resting, 5 dark.
int expression(int code) {
  if (code == 0) return rendered.load();
  if (code < 1 || code > 5) return -1;
  mood.store(code);
  return code;
}

void setup() {
  matrix.begin();
  matrix.clear();
  Bridge.begin();
  while (!Bridge.provide("domino_attend", attend)) delay(1000);
  while (!Bridge.provide("domino_face", expression)) delay(1000);
  while (!Bridge.provide("domino_ambient", ambientCounts)) delay(1000);
#ifdef DOMINO_VEML7700
  Wire1.begin();
  Wire1.setClock(100000);
#endif
}

void loop() {
  static uint32_t start=0;
  static bool looking=false;
  const uint32_t now=millis();
#ifdef DOMINO_VEML7700
  static bool configured=false;
  static uint32_t due=0;
  if (int32_t(now-due)>=0) {
    lightSample.store(65535);
    if (!configured) {
      configured=ambient.begin(now);
      due=now+(configured ? 300 : 5000);
    } else {
      uint16_t counts;
      configured=ambient.sample(now,counts);
      if (configured) lightSample.store(counts);
      due=now+5000;
    }
  }
#endif
  if (pending.exchange(false)) { start=now; looking=true; }
  if (uint32_t(now-start)>=1400) looking=false;
  const int mode=looking ? 6 : mood.load();
  const bool blink=mode!=5 && mode!=6 && now%5100<130;
  const int dx=(mode==2) ? ((now/2500)%2 ? 1 : -1) : 0;
  const bool wink=mode==3 && now%3900<420;
  const int frame=mode*100+(blink?10:0)+(wink?5:0)+dx;
  static int previous=-1;
  if (frame!=previous) {
    memset(pixels,0,sizeof pixels);
    for(int eye=0; eye<2 && mode!=5; ++eye) {
      const int x=1+7*eye+dx;
      const bool closed=blink || mode==4 || (wink && eye==1);
      for(int i=0;i<4;++i) {
        if(closed) pixels[5][x+i]=1;
        else for(int j=0;j<5;++j) {
          if((i==0 || i==3) && (j==0 || j==4)) continue;
          pixels[j+(mode==6?0:2)][x+i]=1;
        }
      }
    }
    matrix.renderBitmap(pixels,8,13);
    previous=frame;
    rendered.store(mode);
  }
  delay(20);
}
