# DMO-10 · Desktop bench and carrier study

## Run the prototype

From the project root run `cargo run --locked --bin domino-desktop`. Select **Send** with “Domino, look at me”. The browser animates the gaze locally. A fixed USB command to the selected board requests one STM32 LED pulse. Success requires exactly one acknowledgment and a zero exit code. Other text is rejected locally. Stop with Control-C. The page is local, with a random loopback port, a per-process token and no cloud service. It has no speech, tracking, persistent personality or motor control.

Run `python3 -B -m unittest discover -s tests/reference` for the six software tests. A manual browser check should include unknown text, a supported command, idle recovery and an unplugged target. The Linux-only LED test from study 01 bypasses the MCU.

## Startup change

The first cold boot showed UNO Q - domino on the Mac and hostname domino. The immediate-start sketch failed registration even after the Router became active. Resetting only the MCU recovered it. The updated build selects wait_linux_boot=yes and retries registration at one-second intervals. The mechanism is consistent with an early registration race. The trial changed both timing and registration handling.

The 80,596-byte image was verified at 0x08100000. SHA-256 e0c24857c98105c8a4672e855c84ecd09bcb607814fb394fe31384fb7522013a. The previous image remains on the board as ~/domino/recovery-immediate.bin. To qualify a new boot, compare /proc/sys/kernel/random/boot_id, check the serial and hostname, then run the normal command without resetting the MCU first. Do not count an upload reset as a power cycle.

## Parts and packaging

| Candidate | Quantity | Decision |
|---|---:|---|
| [Waveshare HDMI LCD H V4](https://www.waveshare.com/wiki/5inch_HDMI_LCD_%28H%29_V4) | 1 | 121 × 89.48 mm overall. Use 148 × 102 mm exterior study, leaving 13.5 mm per side and 6.26 mm top and bottom before walls. Verify connectors and retention from a sample. |
| [ROBOTIS U2D2](https://robotis.us/products/u2d2) | 1 | USB to TTL test candidate for a single smart servo. Budget independent actuator power and verify cable pinout before wiring. Check host USB access separately from Mac ADB mode. |
| [XL330](https://robotis.us/products/dynamixel-xl330-m288-t) and [XL430](https://robotis.us/products/dynamixel-xl430-w250-t) | 1 each for evaluation | Keep pitch balanced. Elbow estimate improved, but the modeled 16 mm pivot cannot contain a complete XL430. Investigate remote actuation and support bearings. |

## Revised linkage

![Side elevations](../../mechanical/revision3.svg)

Run `python3 -B mechanical/revision3.py`. Retain two 68 mm links. Move the base from (0,60) to (34,68) mm and raise the head pivot 4 mm to retain the sleep depth. An intermediate (32,64) version had only 2.12 mm reach reserve. The preferred study leaves 5.49 mm. Across 505 samples the 8 mm radius elbow clears the rim by at least 4.46 mm. Head-only elbow load peaks at 0.148 N·m for 450 g at the wrist. Check the base separately, including servo and link mass. The drawing omits the slots needed through the deck and head, solid link thickness, cable routing and the front interface. No manufacturing release.

## Controller

[RP2350B worksheet](../../electronics/motion_map.csv) · [Generator](../../electronics/motion_map.py) · [Pico SDK function definitions](https://github.com/raspberrypi/pico-sdk/blob/master/src/rp2350/hardware_regs/include/hardware/regs/io_bank0.h)

Pipe the SDK header into the generator. GPIO0–3 use UART0 with flow control. GPIO4–15 serve four axis outputs. GPIO16–19 use SPI0 and 20–21 use I²C0. GPIO22–29 carry encoders, 30–37 limits and 38–39 supervision. GPIO40–47 remain unallocated. The script checks ten peripheral mux names and 40 unique assignments. Still required are the service MCU map, physical pad numbers, startup levels, electrical protection, timing and full schematic. Direct step and direction and serial smart servo carriers need distinct driver circuits.
