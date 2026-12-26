# DMO-21 · Native sensor decoders

Open **Modules → Installed Drivers → Native sensor decoders** and click **Read deskcpu**. The UNO Q reads a thermal zone by type on each request. The report includes the raw millidegree value, gain and native decoder output. Use gain 1 for actual temperature. The virtual driver tools below this panel remain separate.

## Add a decoder

Use only trusted binaries. Installation executes the program under the current Linux account. The program has that account's privileges and runs without a sandbox. The desktop permits listing and reading. Installation and changes require a local board shell. This protocol is for Linux thermal readings. It does not replace the Linux kernel driver.

Use [thermal.c](../../sdk/c/thermal.c) as an example. A separately compiled executable must answer `identify` with `domino.thermal/1` and implement `decode RAW GAIN`. Write one printable line up to 256 bytes and exit zero on success. The manager clears the environment, closes standard input and imposes a two-second direct child deadline. Use a self-contained executable without background workers. Gain is an integer from 1 to 8. A decoder may implement its own conversion. Reject unsupported values.

For a fresh test from the project root, with OUT set to an external build directory and Zig installed, build your own copy and transfer it to the Domino UNO Q.

```sh
zig cc -target aarch64-linux-musl -static -Os sdk/c/thermal.c -o "$OUT/my-decoder"
adb -s "$ANDROID_SERIAL" push "$OUT/my-decoder" /home/arduino/domino/my-decoder
adb -s "$ANDROID_SERIAL" shell
```

In the board shell use a new name. Refresh **List decoders** in the desktop after binding or changing the configuration.

```sh
cd ~/domino
./domino-driver install mycpu ./my-decoder
./domino-driver bind mycpu cpuss0-thermal
./domino-driver list
./domino-driver read mycpu
./domino-driver configure mycpu 1 off
./domino-driver configure mycpu 1 on
./domino-driver detach mycpu
./domino-driver remove mycpu
```

The registry defaults to ~/.local/share/domino/drivers. Detaching drops the stored binding and settings. Removing deletes the installed copy only. If binding fails, inspect /sys/class/thermal/thermal_zone*/type and select an unambiguous sensor type. Reinstalling a name requires removing it first.

Run the [device lifecycle regression](../../tests/decoder-board.sh) on this board with deskcpu installed. The gain 2 reading is a deliberate arithmetic check. The script exercises a temporary second decoder. Run [the desktop test](../../tests/decoder.cjs) with playwright-core and Chrome on the host. Its offline response is injected in the test browser.
