# DMO-22 · P1 display and harness decision

Use the [Waveshare 5inch HDMI LCD (H) V4](https://www.waveshare.com/5inch-HDMI-LCD-H-V4.htm) as the bench reference. The [manufacturer specifications](https://www.waveshare.com/wiki/5inch_HDMI_LCD_%28H%29_V4) give 800 × 480 capacitive touch and 108 × 64.8 mm active area. The included USB-A to micro-B data cable and HDMI connection need access at opposite edges. Assembly fit remains conditional. Do not order a production harness from these numbers.

## Interconnect

The [Arduino UNO Q power specification](https://docs.arduino.cc/tutorials/uno-q/power-specification) states that its USB-C port requests 5 V at 3 A and provides DisplayPort Alt Mode. Use a powered hub supporting that upstream contract, DP Alt Mode to HDMI conversion and a downstream USB data port for touch. Confirm power for the display and hub overhead separately from the upstream contract. The present direct USB ADB connection occupies that port. Preserve recovery access before reconfiguring it. Display negotiation, touch mapping, actual plug dimensions and current remain unverified.

## Why the existing shell needs a change

The vendor STEP located as in DMO-19 puts both side faces at X ±61 mm. HDMI is at Y −29.85, Z 168.55. The approximate micro-B probe centre is at Y −31.75, Z 146.05. Probing outward from those planes in the saved R5 home configuration gives the following nominal free distances in mm.

| Port | Centre ray | Rectangular probe | Minimum across probe |
|---|---:|---:|---:|
| HDMI | 11.44 | 5.5 × 15 | 10.34 |
| USB | 10.74 | 3.5 × 7.5 | 9.82 |

Both 18 mm projections hit the original shell. The probes are design gauges. The vendor model does not include the cable overmolds. A wider plug can have less clearance.

The separate unpowered bench head (archived domino-r5-bench-head.step) has side openings for direct cable access. In the reopened part a 24 mm long HDMI gauge of 11 × 22 mm and a USB gauge of 8 × 13 mm clear the wall. Raising either by 3 mm hits material. These windows are provisional. Check wall strength and plug engagement on a physical sample. Leave the head stationary outside the torso with external leads. Neither the tuck path nor cable fatigue has been qualified with these openings.

Reproduce from the project root with `tools/build-display-access.sh "$OUT"` using an external build directory. The original R5 assemblies remain unchanged. For enclosed operation measure actual connector protrusion, exit direction and minimum bend radius before choosing low-profile leads or a revised display. The neck wire passage has only 7 mm diameter and cannot pass a full-size assembled HDMI plug.
