#pragma once
#include <cmath>
namespace domino {
struct Point {double x,z;};
// Two links in mm. Joint arguments are relative angles in radians.
inline Point tip(double a,double b,double shoulder,double elbow){
    return {a*std::cos(shoulder)+b*std::cos(shoulder+elbow),
            a*std::sin(shoulder)+b*std::sin(shoulder+elbow)};
}
}
