# Domino terminal workbench

Build with `cargo build --locked --release --bin domino-workbench --bin domino-standalone` on Linux. Put both binaries together on your PATH. The terminal calls the existing sandbox manager at `~/domino/domino-app` for package operations. You can edit, check and access the companion without that manager or a desktop process.

## Install on UNO Q over ADB

On the development machine, install the Rust target with `rustup target add aarch64-unknown-linux-musl`. The [installer](../../tools/install-workbench.sh) also requires Bash, ADB, `file` and `shasum`. Run from the repository root. Replace the example serial with the exact identifier from `adb devices`.

```sh
tools/install-workbench.sh --build-only
tools/install-workbench.sh --serial "$ANDROID_SERIAL" --check
tools/install-workbench.sh --serial "$ANDROID_SERIAL" --install
```

1. The local build checks for three static ARM64 Linux executables. The read-only board check verifies the ARM64 account `arduino`, home directory, package manager path, Python, checksum utility and destination. It reports local model availability separately.
2. Installation repeats these checks and builds, stages each binary under `~/domino/bin`, verifies SHA-256 on the board and runs the two help commands. It never opens a serial controller. It refuses unmanaged binary names. The `.workbench-live` symlink selects the active release for all three commands. Previous and interrupted release directories remain on the board. No services, profiles or shell startup files are changed.
3. In an UNO Q terminal, run `export PATH="$HOME/domino/bin:$PATH"`, then `domino-workbench --help`. Use `domino-workbench companion status` to open the local companion profile. The separate `domino-link` command requires a connected controller and an explicit serial port.

For optional local inference with the [existing board model](../../docs/engineering/18-results.md), scope the runtime environment to one command. Model discovery checks files only. Confirm a model response separately.

```sh
models="$HOME/domino/llama-b13661"
DOMINO_MODELS="$models" LD_LIBRARY_PATH="$models" PATH="$models:$PATH" \
  domino-workbench companion ask 'Describe a leaf in one sentence.'
```

To return to a retained release, use the exact directory shown after `Previous release` in the installer output. From `~/domino/bin`, run its `domino-workbench --help` first. Then set `previous` to that directory name and switch the symlink using `ln -s "$previous" .workbench-restore && mv -Tf .workbench-restore .workbench-live`. This changes future invocations. Stop and relaunch any running scheduler separately.

## Create and run a Python project

Use an unused project name. Saving replaces the entire source file. Type or pipe the source into `save`, ending interactive input with Ctrl-D.

```sh
printf 'print(135)\n' | domino-workbench save demo.py
domino-workbench files
domino-workbench show demo.py
domino-workbench check demo.py
domino-workbench run demo.py
domino-workbench logs demo
domino-workbench list
```

Look for `135` in the log. The short example exits on its own. For a long-running project, use `domino-workbench stop demo`. The command `run` installs a new package as `workbench-demo` and starts it only after installation succeeds. Use `install` to leave it stopped. If startup fails after installation, inspect `list` and `logs` before trying `start` again.

## Change an installed app

```sh
domino-workbench edit demo.py 1 'print(136)'
domino-workbench check demo.py
domino-workbench update demo.py
domino-workbench start demo
domino-workbench logs demo
```

Look for `136`. Line numbers begin at 1. Use `save` for multiline edits. The sandbox manager controls update and recovery behavior. To uninstall the package, run `domino-workbench remove demo`. The source stays in the workspace.

## Files and toolchains

- The default directory is `~/.local/share/domino/workbench`. Set `DOMINO_WORKSPACE` to a different private directory (mode 0700) for separate source storage. Installed package names remain shared across workspaces. Projects with the same stem share one package name.
- Use a single UTF-8 file up to 32 KiB. Names take 1–20 ASCII letters, digits or hyphens plus the extension. Use trusted source only. Compilers run under your account.
- Python `.py` uses local `python3` for syntax checking. The manager validates the package for its installed runtime. Rust `.rs` needs `rustc`, the `aarch64-unknown-linux-musl` target and rust-lld. C `.c` and C++ `.cpp` use Zig targeting ARM64 Linux musl. C++ builds omit the standard C++ library. Native `check` compiles and reports the ELF size. Running an app always goes through the manager.

## Local companion

```sh
domino-workbench companion remember 'My desk plant is named Juniper'
domino-workbench companion ask 'What is my desk plant called?'
domino-workbench companion status
```

The sibling [standalone executable](../standalone/README.md) uses `DOMINO_PROFILE`, defaulting here to `~/.local/state/domino-standalone`. Keep this separate from projects. It can recall notes offline without a model.

Run `cargo test --locked --test workbench` for host tests of file handling, Python validation, companion access and manager command ordering. The tests substitute a manager fixture. Verify sandbox execution separately on the board using the commands above.

## Sensor rule and local inference

The separate [domino-sensor](../../tools/domino-sensor) tool needs Python 3.9+
and a trusted Linux file providing one signed integer per read. On the test UNO Q
it is installed at `~/domino/bin/domino-sensor`. For a new installation copy
the executable there alongside the workbench. Use the model environment
described above for inference. The direct reader and rule work without a model.

```sh
s=/sys/class/thermal/thermal_zone3/temp
cat "$s"
~/domino/bin/domino-sensor "$s" 30000 --unit 'millidegrees Celsius'
printf '%s\n' read ask allow ask revoke ask read |
  ~/domino/bin/domino-sensor "$s" 30000 --unit 'millidegrees Celsius' --session
```

The threshold is an example comparison only. Check the adjacent type file on
other devices. Each read compares a fresh sample against the threshold. Only
an explicit ask after allow sends a sample and unit to the local companion.
Revoke affects subsequent asks. Session exit resets consent. This controls
the tool's forwarding only. It cannot restrict separate programs with OS
access to the same file or retract a sample already sent.

For a custom device, substitute its numeric sysfs attribute or a trusted
driver's current reading file. The Qwiic light sensor in
[DMO-15](../../docs/engineering/15-ambient.md) uses STM32 I2C4. It needs a
working sensor and a bridge to Linux before this example can consume it.
An onboard thermal reading does not validate the Qwiic wiring.
