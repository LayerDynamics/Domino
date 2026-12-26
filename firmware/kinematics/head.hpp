#pragma once
namespace domino {
struct HeadPose {
  double drop, pitch, roll, yaw; // mm down from full extension, degrees
  bool valid() const {
    // Centre first. The nested bezel has only 1 mm forward clearance.
    return drop >= 0 && drop <= 38 && __builtin_fabs(pitch) <= 9 &&
           __builtin_fabs(roll) <= 7 && __builtin_fabs(yaw) <= 18 &&
           __builtin_fabs(pitch) + __builtin_fabs(roll) <= 10 &&
           (drop == 0 || (pitch == 0 && roll == 0 && yaw == 0));
  }
};
} // namespace domino
