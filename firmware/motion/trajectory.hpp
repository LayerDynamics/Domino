#pragma once
#include <algorithm>
#include <cmath>
namespace domino {
// Preview only. Actual joint limits and actuators require calibration.
inline bool preview(double from,double to,double t,double duration,double& result){
    if(!std::isfinite(from)||!std::isfinite(to)||!std::isfinite(t)||
       !std::isfinite(duration)||duration<=0)return false;
    double u=std::max(0.,std::min(1.,t/duration));
    result=from+(to-from)*u*u*(3-2*u);
    return std::isfinite(result);
}
}
