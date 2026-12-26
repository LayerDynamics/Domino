# System to Control health check

The System runs on the physical UNO Q. The installed client only transmits
`?` at 115200 8N1. It reports the C6 boot ID, 100 ms tick counter,
missed ticks and motion heartbeat state as newline-delimited JSON. It
does not command motion or authorize power.

## Exercise the physical System before Control is available

From the checkout with an external CARGO_TARGET_DIR and the
[workbench installed](../../system/workbench/README.md), run

```sh
CONTROL_OUT="$CARGO_TARGET_DIR/control-sim" bash simulation/verify-control.sh
python3 -B tests/uno-control.py "$ANDROID_SERIAL" "$CARGO_TARGET_DIR/control-sim/control_service"
```

The second command runs the installed client on this UNO Q. ADB relays a
private pseudo-terminal to the C6 sketch compiled on the host with stub
peripherals. The first case requires ten valid replies with advancing
counters. The second stops the simulated motion heartbeat after 500 ms
and requires the service to report the peer offline. Neither case opens
a physical UART. Replace the serial number only for a different test board.

## Physical link

After verifying the adapter, logic levels and power domains against the
[Control connector map](../../electronics/Control/idc20.csv), use a dedicated
serial port with Control TX to System RX and Control RX to System TX.
Do not share a port with a console. The System must not drive VCTRL.
On the System, set SERIAL_PORT to the verified device path and run

```sh
~/domino/bin/domino-link "${SERIAL_PORT:?select the verified Control UART}" 10
```

Require a zero exit status. A single sample can check presence only.
Multiple samples also reject counter stalls, missed tick increases and
boot identity changes. Peer liveness comes from the C6 heartbeat timeout.
A passing health check cannot establish relay isolation, servo calibration
or safe mechanical travel.
