#pragma once

#include <cmath>
#include <cstdint>

// P4 mechanism, docs/engineering/27-five-bar.md. The two base motors
// close a planar loop. The third joint controls yaw only.
namespace p4 {
struct Pose {
    double y, z, yaw; // wrist mm, degrees
};
struct Joints {
    double deg[3]; // physical crank angles from +Y, then head yaw
};
inline bool inverse(Pose p, Joints &q) {
    if (!(std::abs(p.y) <= 20 && p.z >= 48 && p.z <= 100 && std::abs(p.yaw) <= 12))
        return false;
    for (int i = 0; i < 2; ++i) {
        int side = i ? -1 : 1;
        double a = p.y + 24 * side, b = p.z - 26, d = std::hypot(a, b);
        if (!(d > 26 && d < 94)) return false;
        double angle = std::atan2(b, a) +
            side * std::acos((34*34 - 60*60 + d*d) / (68*d));
        q.deg[i] = angle * 180 / 3.141592653589793;
    }
    q.deg[2] = p.yaw;
    return q.deg[0] >= 108 && q.deg[0] <= 172 &&
           q.deg[1] >= 8 && q.deg[1] <= 72;
}
inline bool forward(Joints q, Pose &p) {
    double y[2], z[2];
    for (int i = 0; i < 2; ++i) {
        double a = q.deg[i] * 3.141592653589793 / 180;
        y[i] = (i ? 24 : -24) + 34 * std::cos(a);
        z[i] = 26 + 34 * std::sin(a);
    }
    double dy = y[1]-y[0], dz = z[1]-z[0], d = std::hypot(dy,dz);
    if (!(dy > 0 && d < 120)) return false;
    double h = std::sqrt(3600-d*d/4);
    if (h*d/3600 < .5) return false;
    p = {(y[1]+y[0])/2 - dz*h/d, (z[1]+z[0])/2 + dy*h/d, q.deg[2]};
    return std::abs(p.y) <= 21 && p.z >= 47 && p.z <= 101 && std::abs(p.yaw) <= 13;
}
}

namespace p4 {
enum class Fault : uint8_t { off, ok, carrier, feedback, limit, lag, deadline, expired };
struct Feedback {
    Joints sensed;
    uint32_t sampled;
    bool online, healthy;
};
inline double error(Joints a, Joints b) {
    double m = 0;
    for (int i = 0; i < 3; ++i) m = std::fmax(m, std::abs(a.deg[i]-b.deg[i]));
    return m;
}
// Single owner, absolute time in MCU milliseconds. No command queue.
// A fault requires deliberate re-arming near the pre-calibrated neutral.
class Controller {
    uint32_t sequence = 0, accepted = 0, previous = 0, behind = 0;
    Joints start{}, target{}, goal{};
    double progress = 0, travel = 0;
    unsigned settled = 0;
    bool active = false;
    Fault reason = Fault::off;
    bool sense(Feedback f, uint32_t now) {
        Pose wrist;
        if (!f.healthy) return stop(Fault::carrier);
        if (!f.online || now-f.sampled > 50) return stop(Fault::feedback);
        if (!forward(f.sensed,wrist)) return stop(Fault::limit);
        return true;
    }
public:
    bool stop(Fault f=Fault::off) {
        active = false;
        reason = f;
        return false;
    }
    Fault state() const { return reason; }
    Joints command() const { return goal; }
    bool busy() const { return active; }
    bool arm(Feedback f, uint32_t now) {
        if (reason==Fault::ok || !sense(f,now)) return false;
        Joints upright{};
        inverse({0,100,0},upright);
        if (error(upright,f.sensed)>1) return stop(Fault::limit);
        goal=f.sensed;
        reason=Fault::ok;
        previous=accepted=now;
        behind=0;
        return true;
    }
    bool request(uint32_t seq, uint32_t sent, uint32_t now, Pose pose) {
        if (reason!=Fault::ok || active || seq<=sequence || now-sent>250 ||
            !inverse(pose,target)) return false;
        start=goal;
        progress=0;
        travel=error(start,target);
        // Reject joint-space shortcuts outside the kinematic workspace.
        for (unsigned i=0; i<=64; ++i) {
            Joints q{};
            for (int k=0; k<3; ++k)
                q.deg[k]=start.deg[k]+(target.deg[k]-start.deg[k])*i/64.;
            Pose check;
            if (!forward(q,check)) return false;
        }
        accepted=now;
        sequence=seq;
        settled=0;
        active=true;
        return true;
    }
    bool tick(Feedback f, uint32_t now) {
        if (reason!=Fault::ok || !sense(f,now)) return false;
        const uint32_t dt=now-previous;
        if (dt>100) return stop(Fault::deadline);
        if (!dt) return true;
        previous=now;
        if (now-accepted>12000) return stop(Fault::expired);
        const double lag=error(f.sensed,goal);
        if (lag>2) {
            settled=0;
            behind+=dt;
            if (behind>=450) return stop(Fault::lag);
            return true;
        }
        behind=0;
        if (!active) return true;
        // Cubic ease in/out, <=15 degrees/s on every joint.
        progress=std::fmin(1.,progress+dt/std::fmax(500.,travel*100.));
        double a=progress*progress*(3-2*progress);
        for (int k=0;k<3;++k)
            goal.deg[k]=start.deg[k]+(target.deg[k]-start.deg[k])*a;
        if (progress==1. && error(f.sensed,target)<.25) {
            if (++settled==3) active=false;
        } else settled=0;
        return true;
    }
};
}
