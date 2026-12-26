# DMO-15 · Native startup and optional ambient light input

## Cold boot on UNO Q

After USB power cycling, boot ID changed from 149ecbfe-a802-452b-9976-8184bd0672e3 to 7a4d9722-17d8-4401-9c71-145e2ce88cf5. At 20.43 seconds /domino serve was running with the face pending. At 29 seconds the STM32 answered and reported mode 4. At 96.70 seconds idle events had advanced from 41 to 43 and mode was 2. A later check returned 44 and mode 1. PID 933, zero container restarts. The old Python container stayed exited. Three greetings and both preference signals persisted. One cycle establishes recovery on this boot only. Matrix readback reports firmware state, not optical output.

Repeat from ~/domino on the board. Record boot ID before and after removing power. Allow the bridge to initialize. Compare status and mode again after an idle interval.

```sh
cat /proc/sys/kernel/random/boot_id
docker inspect domino-companion --format '{{.RestartCount}} {{.State.Pid}} {{.Path}} {{.Args}}'
./companionctl status
./domino-q --ready
./domino-q --frame
```

## Component and wiring decision

Use one [Adafruit 4162](https://www.adafruit.com/product/4162) and one four-pin Qwiic cable for the first bench trial. The breakout fits the existing tray study and allows testing without committing the custom PCB to a sensor footprint. Keep the optional connector accessible when the face is removed. A bare IC would require separate board layout and optical placement qualification. Defer that choice until the trial. No purchase or detection recorded.

Follow the [bus map](../../electronics/light_link.csv). Confirm continuity with power removed, 3.3 V supply and idle line levels before attaching the module. Reserve address 0x10 on that segment. Do not probe by writing to unidentified devices. Start at 100 kHz. Verify pull-ups and waveform on the actual carrier before sharing the bus.

[Wire-compatible C++ driver](../../firmware/drivers/veml7700.hpp) follows the [Vishay register table](https://www.vishay.com/docs/84286/veml7700.pdf). Call begin(millis()) once after bus setup, then sample(millis(), counts) every five seconds. It clears power saving and shutdown, checks configuration readback and waits at least 250 ms before accepting ALS register 4. Forward failed samples as missing, never reuse the last counts. Reinitialize after sensor power loss. Only the mock bus has been tested. STM32 integration and physical bus timing remain open.

## Bench protocol

1. Print the 14 mm (archived light-shield-14.stl) and 24 mm (archived light-shield-24.stl) screens roof down in opaque material. Flip over the existing tray with cables through the ends. Nominal side gaps are 0.65 and 0.40 mm per side for the narrow and wide trays respectively. These loose covers block overhead light too. Aim an open end toward the lamp and a solid side toward the matrix.
2. Compare uncovered, short and tall at one fixed position. For each collect at least 12 fresh samples per condition at five-second intervals. Groups 0 and 1 are lamp off with matrix dark and bright respectively. Groups 2 and 3 repeat with lamp on. Keep gain and integration fixed.
3. Pipe rows of decimal GROUP LOW_BYTE HIGH_BYTE to [domino-light](../../companion/perception/domino-light.rs) calibrate, separately for each setup. It places thresholds one third into each side of the gap between maximum off and minimum on. Reject saturation, inadequate separation and incomplete groups. Select the least restrictive setup that also passes a separate repeat with no false transitions from matrix changes.
4. Run ./domino-light DIM BRIGHT with those counts. Stream monotonic SECONDS LOW_BYTE HIGH_BYTE or SECONDS - for missing data. Three qualifying samples trigger one transition. Missing or saturated readings and gaps over 15 seconds break streaks. Sub-five-second rows are ignored. Output is observational only. Do not infer presence or train personality from light alone.

On the UNO Q the standalone ARM64 binary produced 140 240 for synthetic groups of 20, 40, 340 and 380 counts. Replay synthetic transitions from ~/domino with the following command. Expected output is 10 dim then 30 bright. These values are test fixtures only.

```sh
printf '0 20 0\n5 20 0\n10 40 0\n15 -\n20 84 1\n25 84 1\n30 84 1\n' | ./domino-light 140 240
```

The utility has no daemon, desktop, Python or memory dependency. No automatic acquisition is enabled. Build using the [native build environment](14-native.md) with cargo build --release --locked --target aarch64-unknown-linux-musl --bin domino-light. Run verify.sh and compile tests/test_ambient.cpp with a C++14 compiler to exercise both layers.

## Optional STM32 acquisition build

The UNO Q sketch now registers a read-only `domino_ambient` RPC. Default builds
leave the bus untouched. Only enable DOMINO_VEML7700 after confirming the
module and bus map above. Compile from the repository root using an external
CARGO_TARGET_DIR. These commands do not upload firmware.

```sh
arduino-cli compile --fqbn arduino:zephyr:unoq:wait_linux_boot=yes \
  --build-property "compiler.cpp.extra_flags=-I$PWD/firmware/drivers -DDOMINO_VEML7700" \
  --build-path "$CARGO_TARGET_DIR/uno-light" firmware/boards/uno-q/sketch
CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld cargo build --locked \
  --release --target aarch64-unknown-linux-musl --bin domino-ambient
```

Place the ARM64 domino-ambient executable, tools/domino-ambient-read and
tools/domino-sensor together in ~/domino/bin. The reader uses the existing
domino-companion image and router socket in a temporary network-disabled
container. After an authorized firmware update, run on the UNO Q with the
[workbench model environment](../../system/workbench/README.md) loaded.

```sh
cd ~/domino/bin
./domino-ambient-read
{ sleep 6; echo read; echo ask; echo allow; sleep 6; echo ask; echo revoke; echo ask; sleep 6; echo read; } |
  ./domino-sensor @ambient 240 --session
```

The first command reads raw counts without an Arduino SDK on Linux. Each
sample can be consumed once. An unavailable sample or bus error clears
sharing and yields an error instead of a cached reading. The 240-count
threshold is illustrative. Check the sample changes under different lighting,
the two denied asks, the local model response and the final independent rule.
The earlier filter example remains a separate synthetic test.
