# Pico 2 dual waveform

This standalone owner image replaces the motion sketch. GP6 and GP7 drive
IDC-20 pins 11 and 12 and RoboticsCarrier J5 pins 2 and 3. Both outputs share
a PWM counter and frequency. GP10 and GP11 stay low. The service MCU still
receives the UART0 heartbeat at 115200 baud on the existing peer connection.

Use unloaded 3.3 V logic inputs with a common ground. Reserve GP6, GP7 and
their PWM slice for this sketch. Keep motors isolated during testing. The
firmware cannot detect a second driver, a short or the attached load.

## Compile and test

Run from the project root with Arduino CLI, RP2040 core 5.5.1 and C++14.

```sh
set -e
out="$HOME/.domino/control"
mkdir -p "$out"
c++ -std=c++14 -Wall -Wextra -Werror -I. simulation/control_waveform.cpp -o "$out/control_waveform"
"$out/control_waveform"
ARDUINO_BUILD_CACHE_PATH="$out/cache" arduino-cli compile --jobs 3 \
  --fqbn rp2040:rp2040:rpipico2 --build-path "$out/waveform" \
  --build-property "compiler.cpp.extra_flags=-I$PWD" firmware/boards/domino-control/waveform
```

The host test runs the sketch against a PWM counter model sampled every
microsecond. These commands perform no upload. Actual pad timing needs
an independent logic analyzer.

## Native USB console

Open a DTR-enabled serial console at 115200 and send one command per LF
or CRLF terminated line. For example, `wave 1000 250 750 3000` requests
1 kHz for three seconds with GP6 at 25% and GP7 at 75% duty.

| Command | Behavior |
|---|---|
| `wave Hz A B ms` | Set 50–20000 Hz, two unsigned duty values in thousandths from 0 to 1000 and a 1–5000 ms duration. Restart from phase zero. |
| `status` | Report `running` or `off` without extending the duration. |
| `off` | Switch both pins to low GPIO outputs. |

Use single ASCII spaces. Invalid lines stop output. The sketch checks the
time limit and USB connection each loop. A disconnect recognized by USB
or an expired timer drives both pins low. Reconnection requires a new
command. A 400 ms watchdog resets a stalled loop. Allow for polling and
reset latency. Reset pins can be high impedance, so loads requiring a
defined reset level need external bias. The timer is a software limit,
not an emergency stop.
