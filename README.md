# Domino

Domino is a programmable desk robot built around the Arduino UNO Q and UNO Media Carrier. Its moving head, touchscreen and physical controls share a modular platform you can reuse for other robotics projects.

**Prototype status** — Keep the P4 hardware unpowered. Power protection, cable retention and thermal testing are still open.

## Try the desktop interface

You can explore the desktop without a robot. With Rust, Cargo and Clang installed, run this from the repository root on macOS or Linux.

```sh
DOMINO_TARGET=local ./tools/desktop.sh
```

Open [localhost:63064](http://127.0.0.1:63064/) and select **Memories** to try the offline notebook. Board controls require a configured UNO Q. Press Ctrl+C in the terminal to stop the server.

## Documentation

- [Build and test the software](docs/engineering/14-native.md)
- [Explore the mechanical assembly](mechanical/README.md)
- [Inspect the electronics and wiring](electronics/DominoP4/README.md)
- [Review the design and open issues](docs/engineering/p4-design-gaps.md)
