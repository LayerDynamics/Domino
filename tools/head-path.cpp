// Read-only trajectory preview. The second column is time in milliseconds.
#include "../firmware/motion/head.hpp"
#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  if (argc != 9) {
    fprintf(stderr, "pass start and end: drop pitch roll yaw (mm degrees)\n");
    return 2;
  }
  double x[8];
  for (int i = 0; i < 8; ++i) {
    char *end;
    x[i] = strtod(argv[i + 1], &end);
    if (*end || end == argv[i + 1])
      return 2;
  }
  domino::HeadMotion motion;
  domino::HeadSample s{{x[0], x[1], x[2], x[3]}, 0, false, false};
  if (!motion.start(s, {x[4], x[5], x[6], x[7]})) {
    fprintf(stderr, "pose rejected\n");
    return 2;
  }
  puts("source,ms,drop_mm,pitch_deg,roll_deg,yaw_deg");
  for (int i = 1; i <= 500 && motion.running(); i++) {
    domino::HeadPose p{};
    if (motion.tick(s, 20, p) != HEAD_OK)
      return 3;
    if (!motion.running())
      return 0;
    printf("preview,%d,%.9g,%.9g,%.9g,%.9g\n", 20 * i, p.drop, p.pitch, p.roll,
           p.yaw);
    s.pose = p;
  }
  return 4;
}
