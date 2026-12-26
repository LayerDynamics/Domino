# DMO-14 · Native core and scripting boundary

[DMO-16](16-layout.md) defines the required eight operator areas, source ownership and dual-MCU qualification. Full functionality in each area is required for the product. The prototype coverage column records remaining work.

Revision 0.2 of the specification supersedes runtime descriptions in iterations 01–06. Python is the primary scripting experience for makers. Core operation must remain independent of an interpreter. Rust is the current implementation choice on P0-Q Linux. C++ remains on the STM32. Language support for an application does not dictate the kernel language.

## Active code and ownership

| Layer | Owner | Interface |
| --- | --- | --- |
| Identity, habit learning, feedback and energy | [Native behavior model](../../companion/personality/mind.rs) | Version 1 JSON, learning schema 1, one writer |
| Idle scheduling, event dispatch, persistence, renderer RPC and readiness | [Linux daemon and CLI](../../platform/core/main.rs) | Local Unix socket and MessagePack to Arduino Router |
| Real-time expressions and physical I/O | [C++ STM32 firmware](../../firmware/boards/uno-q/sketch/sketch.ino) | domino_attend and domino_face |
| App installation and lifecycle | [Native host manager](../../platform/application-manager/main.rs) | Docker CLI on Linux. No access to Docker from apps |
| Desktop | [Rust desktop backend](../../desktop/backend/main.rs) and [UI](../../desktop/frontend/face.html) | Fixed commands over ADB. No memory writer |
| Python | Optional applications, engineering tools and [historical test oracle](../../tests/reference/) | No Python code in the core image |

A status request does not train the profile. Idle, learning and matrix updates continue with the desktop closed. A zero-sequence readiness query may be repeated. A positive attention request is issued once per greeting command. The daemon rejects unknown schema versions, locks its state directory and flushes the temporary file before atomic replacement and directory sync. Keep a separate backup before upgrades.

## Build and verification

Use a Rust toolchain with file locking support, rust-lld and aarch64-unknown-linux-musl installed. From the project root on the Mac, choose an external build directory. Python is used only for differential tests and client tests in this sequence.

```sh
export CARGO_TARGET_DIR="$HOME/.domino/native-target"
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld
cargo build --manifest-path Cargo.toml --release --locked --target aarch64-unknown-linux-musl
./verify.sh
adb -s "$ANDROID_SERIAL" shell 'docker top domino-companion -eo pid,args'
adb -s "$ANDROID_SERIAL" shell '~/domino/companionctl status'
adb -s "$ANDROID_SERIAL" shell '~/domino/domino-q --frame'
```

For a fresh equivalent board, stage the two binaries domino and domino-app with `tools/companionctl`, `tools/domino-q` and `system/init/start-companion.sh` in ~/domino. Set executable bits. Confirm the target hostname, matrix firmware, Router and Docker are ready. Run start-companion.sh once. It imports a filesystem containing just the native executable and starts a restricted container. The Arduino image is required only for Python apps. Never run both identity writers against the same directory.

The installed board has its previous stopped domino-python-r6 container with restart disabled. Pre-cutover state and launchers are in ~/domino-native-r7/backup. Before rollback, stop native service, disable its restart, preserve current memory and release the container name. Restore the original launchers, rename the old container to domino-companion, restore its restart setting and start it. Use the latest compatible memory. Restoring a snapshot rolls back subsequent experiences.

## Independent applications

Run ~/domino/domino-app on the board. Names are alphanumeric with optional hyphens. Install copies one file. Native apps need statically linked ARM64 Linux executables. Python apps use the pinned Arduino interpreter image. Both run under an unprivileged user with a read-only filesystem, no network and no device access in this first profile. Applications currently demonstrate independent execution, not peripheral delegation.

```sh
cd ~/domino
./domino-app install demo python /path/to/counter.py
./domino-app start demo
./domino-app list
./domino-app logs demo
./domino-app update demo native /path/to/static-counter
./domino-app stop demo
./domino-app remove demo
```

[Examples](../../applications/examples/) include C, C++ and Python counters. Cross-build with zig cc -target aarch64-linux-musl -Os -static for C. Add -nostdlib++ for the supplied C++ example which uses only libc. Updating a running app stops that app and tests its replacement for early exit over 500 ms. Early failure restarts its previous version. This check does not establish ongoing health, crash-proof transactions or hard timing guarantees.

## Evidence and remaining work

- Six Rust tests, including a 760-event comparison against the prior behavior over 40 simulated days. Eleven historical reference tests and six desktop, simulator and probe tests passed.
- On the test board, the native reader round-tripped a copied profile. The live file matched the cutover backup at launch. Its checksum remained unchanged across a service restart. Idle count advanced with desktop stopped. The STM32 returned mode 6 during an isolated greeting. The real greeting count remained unchanged.
- C and Python counted concurrently on the board. Replacement with C++ did not restart Python. A deliberately failing Python update restored the prior app while C++ kept counting. The core PID stayed 5654 across the lifecycle trial. The later explicit restart changed it. Test apps were removed.
- V28 covers the native boundary on P0-Q. V21 and V22 remain partial. Wi-Fi lifecycle management, editable visual automation, local AI assistance, additional interpreter packages, permissioned peripheral access and external timing checks still need implementation or verification. Native Linux scheduling is not a real-time qualification of the future dual-MCU Domino RT. Full board power-cycle testing of this version remains open.
