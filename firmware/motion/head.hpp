#pragma once
#include "../kinematics/head.hpp"
#include "head_limits.h"
namespace domino {
// One request at a time. Each point must be acknowledged by fresh measured
// feedback before the next sample. Call at 20 ms, elapsed from monotonic clock.
struct HeadSample {
  HeadPose pose;
  unsigned age_ms;
  bool upper, lower;
};
class HeadMotion {
  HeadPose goal{}, demand{};
  bool active = false;
  unsigned wait = 0;
  head_fault fault = HEAD_OK;
  static double delta(double x) { return __builtin_fabs(x); }
  static double max(double a, double b) { return a > b ? a : b; }
  static double angle_error(HeadPose a, HeadPose b) {
    return max(delta(a.pitch - b.pitch),
               max(delta(a.roll - b.roll), delta(a.yaw - b.yaw)));
  }
  head_fault stop(head_fault f) {
    active = false;
    return fault = f;
  }
  static head_fault sense(HeadSample s, int dir) {
    if (!s.pose.valid())
      return HEAD_SENSOR;
    return head_guard(s.upper, s.lower, dir, s.age_ms, s.pose.drop);
  }

  // Normalize measured deadbands only. Never relax requested poses.
  static void normalize(HeadSample &s) {
    if (s.upper && s.pose.drop >= 0 && s.pose.drop <= .1)
      s.pose.drop = 0;
    if (s.lower && s.pose.drop >= 37.9 && s.pose.drop <= 38)
      s.pose.drop = 38;
    if (delta(s.pose.pitch) <= .02 && delta(s.pose.roll) <= .02 &&
        delta(s.pose.yaw) <= .02)
      s.pose.pitch = s.pose.roll = s.pose.yaw = 0;
  }

public:
  bool start(HeadSample s, HeadPose target) {
    if (active || fault != HEAD_OK || !target.valid())
      return false;
    normalize(s);
    auto f = sense(s, 0);
    if (f != HEAD_OK) {
      stop(f);
      return false;
    }
    goal = target;
    demand = s.pose;
    active = true;
    wait = 0;
    return true;
  }
  bool running() const { return active; }
  void cancel() { active = false; }
  bool reset(HeadSample s) {
    normalize(s);
    if (active || sense(s, 0) != HEAD_OK)
      return false;
    fault = HEAD_OK;
    return true;
  }
  // No output on fault, cancellation or completion. Caller must de-energize.
  head_fault tick(HeadSample s, unsigned elapsed, HeadPose &out) {
    if (!active)
      return fault;
    if (elapsed < 20 || elapsed > 100)
      return stop(HEAD_LINK);
    normalize(s);
    auto f = sense(s, 0);
    if (f != HEAD_OK)
      return stop(f);
    bool movingLift = demand.drop != goal.drop;
    bool centering = movingLift && angle_error(demand, {}) > 0;
    bool boundary = (movingLift && !centering && angle_error(s.pose, {}) > 0) ||
                    (goal.drop == 0 && demand.drop == 0 && s.pose.drop != 0);
    if (delta(s.pose.drop - demand.drop) > .1 ||
        angle_error(s.pose, demand) > .2 || boundary) {
      wait += elapsed;
      if (wait >= 500)
        return stop(HEAD_FOLLOW);
    } else {
      wait = 0;
      if (!movingLift && angle_error(demand, goal) == 0)
        return stop(HEAD_OK);
      if (movingLift && !centering) {
        double d = goal.drop - demand.drop;
        demand.drop =
            delta(d) <= .25 ? goal.drop : demand.drop + (d > 0 ? .25 : -.25);
      } else {
        auto end = centering ? HeadPose{} : goal;
        double n = angle_error(demand, end);
        if (n <= .5)
          demand = end;
        else {
          demand.pitch += (end.pitch - demand.pitch) * .5 / n;
          demand.roll += (end.roll - demand.roll) * .5 / n;
          demand.yaw += (end.yaw - demand.yaw) * .5 / n;
          if (delta(demand.pitch) + delta(demand.roll) > 10)
            demand.roll =
                (demand.roll < 0 ? -1 : 1) * (10 - delta(demand.pitch));
        }
      }
    }
    if (!demand.valid())
      return stop(HEAD_SENSOR);
    int dir = (demand.drop > s.pose.drop) - (demand.drop < s.pose.drop);
    f = sense(s, dir);
    if (f != HEAD_OK)
      return stop(f);
    out = demand;
    return HEAD_OK;
  }
};
} // namespace domino
