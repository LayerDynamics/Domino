# Community expression adapter v1

An adapter is a separate process. Read one UTF-8 JSON object per line from
stdin and emit one terminal frame per line on stdout. Flush every frame.
Use only the top-level integer expression from standalone status or run.
Skip the initial run message `{"service":"standalone","ready":true}`.
Ignore extra fields. Codes 1 through 5 mean calm, curious, playful, resting
and dark. Dark must replace the previous eyes with spaces. Reject malformed
input and unsupported codes with a nonzero exit status. No access to the
profile directory, network, actuators or board SDK is required. Use trusted
adapters only. Status can contain private history, so filter before piping.

The Domino team maintains terminal.py as a Python 3 reference implementation.
It targets a text terminal and drives no physical ports. To add another
display, implement the same five frames, document dependencies, limits and
ownership, and run the checks with your executable path as the adapter.

```sh
domino-standalone run 2 | python3 -u platform/ports/terminal.py
printf '%s\n' '{"expression":2}' '{"expression":5}' | python3 platform/ports/terminal.py
```

## Build sheets and capability differences

* UNO Q, Linux ARM64 plus STM32, powered over USB. Use
  [workbench installation](../../system/workbench/README.md). The existing
  STM32 matrix and the optional local llama.cpp model are separate from
  the terminal adapter. Check the running sketch with ~/domino/domino-q --ready.
* Apple Silicon Mac16,6, native macOS ARM64, internal display and keyboard.
  Build with cargo build --locked --bin domino-standalone. Use the same
  [private profile commands](../../system/standalone/README.md). No STM32,
  radio, servo controller or motor power path is assumed. This is a software
  port, not the second complete commercial robot required by V24.

The portable test uses no custom PCB, desktop service or language model.
It checks idle behavior, a learned preference, local memory, expression,
and export or restore. Each run needs a fresh private profile. Restore
only to an unused directory. The rule is the same executable on both hosts.
Voice, reboot, physical expressions, replacement controls and mechanical
travel require separate evidence.
