#include "../firmware/motion/head.hpp"
#include <cassert>
#include <cmath>
using namespace domino;
int main() {
  HeadMotion m;
  HeadSample s{{0, 6, -4, 18}, 0, true, false};
  HeadPose out{}, sleep{38, 0, 0, 0}, look = s.pose;
  assert(!m.start(s, {1, 0, 0, 1}));
  assert(!m.start(s, {0, 4, 6.000001, 0}));
  assert(!m.start(s, {0, 0, 0, NAN}));
  assert(m.start(s, sleep));
  for (int i = 0; i < 25; i++)
    assert(m.tick(s, 20, out) == HEAD_OK);
  assert(m.tick(s, 20, out) == HEAD_FOLLOW && !m.running());
  assert(!m.start(s, look));
  s.age_ms = 101;
  assert(!m.reset(s));
  s.age_ms = 0;
  assert(m.reset(s) && m.start(s, sleep));
  s.lower = true;
  assert(m.tick(s, 20, out) == HEAD_SENSOR);
  s = {{.05, 0, 0, 0}, 0, true, false};
  assert(m.reset(s) && m.start(s, look));
  assert(m.tick(s, 20, out) == HEAD_OK && out.drop == 0 && out.yaw > 0);
  m.cancel();
  assert(!m.running());
  s.pose.drop = .2;
  assert(m.start(s, look) && m.tick(s, 20, out) == HEAD_LIMIT);
  s.pose = {0, .01, 0, 0};
  assert(m.reset(s) && m.start(s, sleep));
  for (int i = 0; m.running(); i++) {
    assert(i < 400 && m.tick(s, 20, out) == HEAD_OK);
    if (!m.running())
      break;
    assert(out.drop >= s.pose.drop && out.drop - s.pose.drop <= .25 &&
           out.valid());
    // Independently rate-limited sensor follows at most 0.125 mm per tick.
    if (s.pose.drop < out.drop)
      s.pose.drop += .125;
    s.upper = false;
    s.lower = s.pose.drop == 38;
  }
  assert(s.pose.drop == 38 && m.start(s, look));
  assert(m.tick(s, 101, out) == HEAD_LINK);
  assert(m.reset(s) && m.start(s, look));
  s.age_ms = 101;
  assert(m.tick(s, 20, out) == HEAD_LINK);
}
