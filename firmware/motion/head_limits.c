#include "head_limits.h"
enum head_fault head_guard(int up, int down, int direction, unsigned age_ms,
                           double measured_mm) {
  if (age_ms > 100)
    return HEAD_LINK;
  if (!(measured_mm >= 0 && measured_mm <= 38) ||
      (up && down) || (up && measured_mm > 0.25) ||
      (down && measured_mm < 37.75))
    return HEAD_SENSOR;
  if ((up && direction < 0) || (down && direction > 0))
    return HEAD_LIMIT;
  return HEAD_OK;
}
