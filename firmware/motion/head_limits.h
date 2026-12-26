#pragma once
#ifdef __cplusplus
extern "C" {
#endif
// Down is positive. Inputs are debounced, active-high, and independent of
// position.
enum head_fault { HEAD_OK, HEAD_LINK, HEAD_LIMIT, HEAD_SENSOR, HEAD_FOLLOW };
enum head_fault head_guard(int up, int down, int direction, unsigned age_ms,
                           double measured_mm);
#ifdef __cplusplus
}
#endif
