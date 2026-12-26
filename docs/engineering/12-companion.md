# DMO-12 · The onboard companion

**Historical implementation.** Use [DMO-14](14-native.md) for deployment. The old Python companion is now a test reference.

## Operation

The UNO Q owns the state. Keep it powered. Close the desktop tab or stop the local server and its timer continues. Reopen http://127.0.0.1:63064/ or launch `cargo run --locked --bin domino-desktop` from the project if stopped. Reload old tabs when replacing the server. Status polling reads the state every 12 seconds while visible. Only successful greetings increment memory. The previous browser counter is separate and has not been imported.

On the selected UNO Q, run these from the Mac individually.

```sh
adb -s "$ANDROID_SERIAL" shell '~/domino/companionctl status'
adb -s "$ANDROID_SERIAL" shell '~/domino/companionctl greet'
adb -s "$ANDROID_SERIAL" shell '~/domino/companionctl quiet'
adb -s "$ANDROID_SERIAL" shell '~/domino/companionctl resume'
adb -s "$ANDROID_SERIAL" shell '~/domino/domino-q --frame'
```

Quiet hides idle eyes. A deliberate greeting still looks up. The container domino-companion has no network, runs as the board user and is configured to restart unless explicitly stopped. Its private state is /home/arduino/.local/state/domino/memory.json on the board. A single writer replaces it atomically and syncs changes. Preserve this file on upgrades. The service stores no raw speech, camera data or chat content. A container restart preserved traits, mood, greeting count and energy. Full power-loss startup of this new service and firmware combination remains untested.

The former Python deployment has been retired. See [native deployment](14-native.md). Never run two profile writers.

## Behavior and expression

The first board profile drew curiosity 67 and sociability 44. They remain stable. Every 45–90 seconds after an initial 15-second tick, a weighted choice updates mood. Curiosity favors looking around. A greeting in the last three minutes makes playful behavior possible, weighted by sociability plus up to 20 points of prior greetings. Acknowledged greetings restore eight energy points. Active moments use nine, calm moments use four. Below 25 the companion rests and restores 14 per tick until reaching at least 65. These are editable heuristics. There is no language model, recognition of individual people, sensor-driven inference or learned trait model yet.

| MCU readback | Behavior |
|---|---|
| 1 | Open eyes with periodic blink |
| 2 | Curious side glances |
| 3 | Playful wink |
| 4 | Resting lids |
| 5 | Blank idle display |
| 6 | 1.4-second upward greeting |

The [sketch](../../firmware/boards/uno-q/sketch/sketch.ino) draws two eyes using Arduino_LED_Matrix. The face RPC reports the last mode submitted to the library. A positive attention command schedules a glance. A zero probe checks readiness. The 80,276-byte sketch was verified by OpenOCD after writing. SHA-256 ffff92a5f28f01efedf9acd419421d06ddabded534f723de6dc79d4573e515e4. The earlier sketch and image remain in ~/domino/recovery-r4.ino and recovery-r4.bin on the board. Keep the Zephyr 1.1.0 wait-for-Linux build setting.

## Tilt diagnosis and development parts

The original desktop appended an unavailable message after every accepted LED response. Its Linux command explicitly instantiated Session(axis=False). There is no attached actuator and no firmware endpoint for motion. The updated UI rotates the preview four degrees. The board reports not_configured. Do not translate that preview angle into a motor position without a calibrated fixture and feedback.

Use the pivot selector (archived pitch-selector.stl) in place of the earlier flat head. The right-hand edge recess marks the screen. The notch identifies the central M3 bore. Nine bores at 5 mm pitch allow a ±20 mm horizontal study. Try one position at a time by hand with the earlier link fixture. Measure balance using a representative head mass and lever arm. The space gauge (archived xl330-envelope.stl) is a hollow 20 × 34 × 26 mm bounding box. It omits mounting tabs, output geometry, hardware and cable bends. Both are unpowered fit studies, exported and reopened as solid meshes, unprinted.

[ROBOTIS XL330-M288-T data](https://robotis.us/products/dynamixel-xl330-m288-t) informs the [power and torque screening table](../../electronics/tilt_budget.csv). At 5 V and 1.47 A stall, input is 7.35 W. A proposed 0.15 V drop limit allows about 0.102 ohm total loop resistance including contacts. Keep actuator power separate from UNO Q logic. Do not intentionally stall the actuator. At 450 g and twice the static gravity load, the 0.104 N·m estimated continuous rating allows 11.8 mm offset before dynamics, harness drag and friction. Start within 10 mm and measure temperature and current. No actuator selection is final.

## Checks

Run `python3 -B -m unittest discover -s tests/reference` and `python3 -B electronics/tilt_budget.py`. Regenerate the two STLs using mechanical/fixture/pitch.py with the fixture dependencies in DMO-11. The board ran idle events with the Mac server stopped. Verify optically that the eyes are upright, look up on greeting, then return to idle. No motor output is enabled.
