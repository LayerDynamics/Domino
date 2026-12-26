#include "../firmware/boards/domino-control/motion/p4.hpp"
#include <cassert>
#include <cstdio>

static void check_geometry() {
    p4::Joints q;
    p4::Pose measured;
    assert(p4::inverse({-20,80,12},q));
    assert(std::abs(q.deg[0]-168.147529)<.001);
    assert(std::abs(q.deg[1]-69.72954)<.001);
    assert(p4::forward(q,measured));
    assert(std::abs(measured.y+20)<.001 && std::abs(measured.z-80)<.001);
    printf("P4-control look y=%.3f z=%.3f yaw=%.3f\n", measured.y,measured.z,measured.yaw);
}

// Feedback comes from an independent rate- and acceleration-limited actuator
// plant. Commanded angles are never copied into the measurement register.
namespace {
using namespace p4;
struct Rig {
    Controller c;
    Joints shaft{{119.027805855,60.972194145,0}}, velocity{};
    uint32_t now=0xffffff00;
    bool jammed=false;
    Feedback sample() {
        Joints reading=shaft;
        for (auto &a : reading.deg) a=std::round(a*4096/360)*360/4096;
        return {reading,now-12,true,true};
    }
    bool step() {
        auto demand=c.command();
        for (int i=0;i<3;++i) {
            double &v=velocity.deg[i], &p=shaft.deg[i];
            double delta=18*(demand.deg[i]-p)-v;
            v+=std::fmax(-5.,std::fmin(5.,delta));
            v=std::fmax(-24.,std::fmin(24.,v));
            if (!jammed) p+=v*.04;
        }
        now+=40;
        return c.tick(sample(),now);
    }
    void go(unsigned seq,Pose pose) {
        assert(c.request(seq,now,now,pose));
        assert(!c.request(seq+1,now,now,pose));
        unsigned steps=0;
        while (c.busy()) {
            assert(step());
            assert(++steps<250);
        }
        Pose got{};
        assert(forward(shaft,got));
        assert(std::hypot(got.y-pose.y,got.z-pose.z)<.3);
        assert(std::abs(got.yaw-pose.yaw)<.2);
        printf("measured y=%.3f z=%.3f yaw=%.3f duration_ms=%u\n",got.y,got.z,got.yaw,steps*40);
    }
};
}
int main() {
    check_geometry();
    // Withhold the next planner segment while the local controller keeps ticking.
    Rig link;
    assert(link.c.arm(link.sample(),link.now));
    const auto sent=link.now;
    assert(link.c.request(1,sent,sent,{-20,80,12}));
    for(unsigned i=0;link.c.busy();++i) {
        assert(i<250);
        assert(link.step());
    }
    const auto held=link.c.command();
    assert(link.now-sent>250);
    assert(!link.c.request(2,sent,link.now,{0,100,0}));
    assert(!link.c.request(1,link.now,link.now,{0,100,0}));
    for(int i=0;i<10;++i) {
        assert(link.step() && !link.c.busy());
        for(int k=0;k<3;++k) {
            assert(link.c.command().deg[k]==held.deg[k]);
            assert(std::abs(link.sample().sensed.deg[k]-held.deg[k])<0.3);
        }
    }
    printf("Planner silent %u ms, delayed and duplicate rejected, held 400 ms, fresh resume\n",
           unsigned(link.now-sent));
    link.go(2,{0,100,0});
    Rig r;
    assert(r.c.arm(r.sample(),r.now));
    assert(!r.c.request(1,r.now-251,r.now,{0,100,0}));
    assert(!r.c.request(1,r.now,r.now,{0,102,0}));
    r.go(1,{0,48,0});
    r.go(2,{0,100,0});
    r.go(3,{-20,80,12});
    assert(!r.c.request(3,r.now,r.now,{0,100,0}));
    r.go(4,{0,100,0});
    r.jammed=true;
    assert(r.c.request(5,r.now,r.now,{0,48,0}));
    while (r.step()) {}
    assert(r.c.state()==Fault::lag);
    assert(!r.c.request(6,r.now,r.now,{0,100,0}));
    r.jammed=false;
    r.velocity={};
    assert(r.c.arm(r.sample(),r.now));
    assert(!r.c.request(5,r.now,r.now,{0,100,0}));
    r.go(6,{0,48,0});
    Feedback f=r.sample();
    f.online=false;
    assert(!r.c.tick(f,r.now) && r.c.state()==Fault::feedback);
    assert(!r.c.arm(r.sample(),r.now)); // sleep is not the neutral reference
    Rig lost;
    assert(lost.c.arm(lost.sample(),lost.now));
    f=lost.sample(); f.healthy=false;
    assert(!lost.c.tick(f,lost.now) && lost.c.state()==Fault::carrier);
    assert(lost.c.arm(lost.sample(),lost.now));
    lost.now+=101;
    assert(!lost.c.tick(lost.sample(),lost.now) && lost.c.state()==Fault::deadline);
    assert(lost.c.arm(lost.sample(),lost.now));
    f=lost.sample(); f.sampled-=60;
    assert(!lost.c.tick(f,lost.now) && lost.c.state()==Fault::feedback);
    assert(lost.c.arm(lost.sample(),lost.now));
    while (lost.step()) {}
    assert(lost.c.state()==Fault::expired);
    puts("P4-control poses=3 recovered=1 faults_rejected=stall,carrier,stale,missing,deadline,expiry");
}
