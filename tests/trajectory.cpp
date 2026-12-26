#include "../firmware/motion/trajectory.hpp"
#include "../firmware/kinematics/planar.hpp"
#include "../sdk/cpp/domino.hpp"
#include <cassert>
int main(){
    double angle=0;
    assert(!domino::preview(0,1,1,0,angle));
    assert(domino::preview(0,acos(-1.),1,2,angle));
    auto p=domino::tip(40,30,0,angle);
    assert(std::abs(p.x-40)<1e-6 && std::abs(p.z-30)<1e-6);
    assert(domino_valid(domino::heartbeat(1,2).data()));
}
