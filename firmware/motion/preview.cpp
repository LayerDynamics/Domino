#include "head.hpp"
// Four doubles per frame. Caller provides room for capacity frames.
extern "C" int domino_path(const double *v, double *frames, int capacity) {
  domino::HeadMotion motion;
  domino::HeadSample s{{v[0], v[1], v[2], v[3]}, 0, false, false};
  if (!motion.start(s, {v[4], v[5], v[6], v[7]}))
    return -1;
  int n = 0;
  while (motion.running()) {
    domino::HeadPose p{};
    if (motion.tick(s, 20, p) != HEAD_OK)
      return -2;
    if (!motion.running())
      break;
    if (n >= capacity)
      return -3;
    frames[4 * n] = p.drop;
    frames[4 * n + 1] = p.pitch;
    frames[4 * n + 2] = p.roll;
    frames[4 * n + 3] = p.yaw;
    s.pose = p;
    ++n;
  }
  return n;
}
