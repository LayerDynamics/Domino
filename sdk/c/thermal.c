// Domino thermal-v1. The host supplies a raw millidegree reading and gain.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
  if (argc == 2 && !strcmp(argv[1], "identify")) {
    puts("domino.thermal/1");
    return 0;
  }
  if (argc != 4 || strcmp(argv[1], "decode")) return 2;
  char *end;
  long raw = strtol(argv[2], &end, 10);
  if (end == argv[2] || *end || raw < -273150 || raw > 500000) return 2;
  long gain = strtol(argv[3], &end, 10);
  if (end == argv[3] || *end || gain < 1 || gain > 8) return 2;
  printf("%.3f C\n", (double)raw * gain / 1000.);
  return 0;
}
