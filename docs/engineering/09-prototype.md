# DMO-09 · Prototype iteration 02

## Neck and actuator selection

Run `python3 -B mechanical/neck_study.py` for the [planar model](../../mechanical/neck_study.py). It interpolates 505 samples including repeated endpoints over sleep → idle → attend → stretch → idle → sleep. Two 68 mm links start at a pivot 60 mm above the desk. The rear-folding solution reaches all targets mathematically. Base rotation spans 107–149°, relative elbow −117 to −34°, relative wrist −73 to −31°. These are geometric angles, never servo commands.

**Reject the current rear fold for enclosure release.** At sleep the elbow center sits 58 mm behind center at height 95.5 mm. The current 92 mm opening ends at 46 mm. That leaves the pivot in the rear rim, only 5 mm inside the outer wall. Try offsetting the base forward and providing a local rear cutout. Evaluate link thickness, internal head slots, harness clearance and obstruction along the full trajectory before printing.

| Candidate | Evidence and disposition |
|---|---|
| [ROBOTIS XL330-M288-T](https://robotis.us/products/dynamixel-xl330-m288-t) | 0.52 N·m stall at 5 V. Vendor 20% estimate gives 0.104 N·m. First pitch fixture candidate if the center of mass can be brought within 10 mm of the pivot, requiring about 0.044 N·m at 450 g. |
| [ROBOTIS XL430-W250-T](https://robotis.us/products/dynamixel-xl430-w250-t) | Vendor estimated rated torque 0.28 N·m. The elbow needs up to 0.256 N·m just for a 450 g point mass at the wrist. Too little allowance for links, acceleration or offset. Study counterbalance or reduction first. |

These estimates are screening values. Measure balance with a dummy load and include output bearing loads, holding temperature, sound and stop behavior before choosing hardware.

## Carrier contact study

[Contact worksheet](../../electronics/carrier.csv) · [Generator](../../electronics/carrier.py)

Run `python3 -B electronics/carrier.py`. Two banks of 32 conceptual contacts cover 32 motion signals and 12 service signals alongside power, return and recovery. I²C and the two supervisory signals currently overflow onto the underside. Provide accessible pads for all four so builders can bypass the carrier. Reserve separate debug pads for full programming interfaces. The map assumes a step and direction carrier. A smart servo adapter instead needs a direction-controlled serial interface and its own power input. Do not connect a servo rail to logic input contacts. Pin mux, electrical ratings, alternate serial functions and package layout remain open.

## UNO Q · installed command

```sh
adb -s "$ANDROID_SERIAL" shell '/home/arduino/domino/domino-q "Domino, look at me"'
```

Board hostname domino. The Linux command runs on demand in the installed Arduino image, with networking disabled and the router socket group added for this invocation. One session submits the same ID twice to test deduplication. Expect one STM32 accepted line, unavailable tilt, idle and duplicate. Unsupported text must produce no acceptance. No listener or desktop service is needed.

The [runner](../../tools/domino-q) uses [MessagePack RPC](../../tests/reference/attention.py) with the [sketch](../../firmware/boards/uno-q/sketch/sketch.ino). The Linux-only LED experiment in DMO-08 uses a separate indicator. The RPC acknowledges scheduling the STM32 blue LED3 pulse. It cannot prove visual output.

Native build with Zephyr 1.1.0, RouterBridge 0.4.4 and immediate boot. [Board build helper](../../firmware/boards/uno-q/build-on-board.sh) rebuilds only. The installed 80,384-byte dynamic image at 0x08100000 has SHA-256 e794de46f1cc3f0abef0d291486eb96642c8f59500208766aa6f6b2df4ea36ce. OpenOCD verified the image after 8 KiB writes. The existing Zephyr core was retained. The MCU accepted the request again after reset. Whole-board power cycling remains untested.

The old recorder container, launch scripts, motion database and temporary board backups were removed. Shared Arduino components and SSH host keys were preserved.
