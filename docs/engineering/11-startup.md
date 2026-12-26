# DMO-11 · Cold boot and unpowered fit test

## Startup acceptance

The boot ID changed from 7dd97d36-ca85-49f5-aefd-fbc87e725e13 to 149ecbfe-a802-452b-9976-8184bd0672e3 on UNO Q. The USB name was UNO Q - domino. Linux Router opened serial at 17.04 s. Calls launched at uptime 19.69 and 26.05 s returned method unavailable. The call launched at 31.84 s and the following check at 39.75 s were acknowledged with no manual reset. One observed cold start establishes automatic recovery. These are request start times, not registration timestamps.

Run `adb -s "$ANDROID_SERIAL" shell '/home/arduino/domino/domino-q --ready'`. Firmware returns zero without scheduling an LED pulse for a zero sequence. The Linux client now retries only explicit unregistered replies to this non-actuating request, at most 21 attempts with 1 s gaps. It sends the positive action once. Missing ADB, Docker or Router socket is a separate failure. Desktop timeout 34 s. This client was added after cold boot and tested live after registration. Delayed registration is covered by a scripted test.

## Desktop

Run `cargo run --locked --bin domino-desktop` only if the local server is stopped. Use http://127.0.0.1:63064/ and refresh an existing tab after changing the server. The browser remembers the number of accepted greetings for this origin. From greeting three it repeats a brief eye squeeze. Reduced motion suppresses the extra animation. Reset memory clears that count. No dialogue is stored. Verified in a disposable browser profile with three successful commands, reload and reset. This is an initial behavior experiment.

## Print and measure

Single plate (archived domino-fit-plate.stl) · Gauge only (archived hole-gauge.stl) · [Generator](../../mechanical/fixture/build.py) · [Target poses](../../mechanical/revision3.svg)

1. Slice flat in mm at 100% scale. Suggested trial is PLA+, 0.20 mm layers, three walls, no supports. The five shells occupy 218 × 142 × 4 mm together. Disable auto-scaling. Print the gauge separately first if hole sizing is uncertain. From the notched end, the holes are 3.2, 3.4 and 3.6 mm. Try the intended M3 screw without forcing it. The assembly uses 3.4 mm bores.
2. Gather three M3 screws, washers, spacers and nuts. Choose lengths after measuring each stack. Lay the profiles flat with the torso opening up and its pivot to the right. The recessed edge of the head faces right. Stack torso, lower link, upper link and head in separate parallel planes. Join only adjacent pairs at each pivot. Add spacing for screw heads and nuts where projections overlap. Leave each pivot free to turn.
3. Check link centers at 68 mm and base center at 97 mm from the left, 68 mm from the bottom. At neutral, place the head pivot 164 mm above the datum and centered across the torso. Try sleep at 135 mm, attend at 181 mm and 18 mm forward, and stretch at 194 mm. Measure projected rear-rim clearance and photograph any overlap with a scale in frame.
4. Record material, hole fit, heights, elbow path and binding. This hand-operated profile fixture checks geometry only. Layers can pass over one another. It cannot establish enclosure clearance, strength, servo fit or safe powered travel.

Regeneration used Python 3.12, manifold3d 4.0.0, trimesh 5.2.6 and NumPy 2.6.0rc1. The generator checks each exported STL for a single connected volume and the assembled plate for volume, separation and triangle count. No print or slicer test yet.

## Bench components and electrical plan

Use the [ESP32-C6-DevKitC-1 v1.2 header table](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c6/esp32-c6-devkitc-1/user_guide.html), [ESP-IDF UART pin routing](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c6/api-reference/peripherals/uart.html) and [Pico 2 pinout](https://pip-assets.raspberrypi.com/categories/1005-raspberry-pi-pico-2/documents/RP-008301-DS-1-Pico-2-Pinout.pdf). One of each is proposed for transport testing. Confirm inventory and revisions before acquiring parts. Pico 2 covers the low GPIO link only. The full proposed 40-pin assignment still requires a larger breakout.

[Harness table](../../electronics/bench_link.csv) · [Cross-check](../../electronics/bench_link.py)

Keep the DevKit console free. Explicitly assign UART1 TX/RX/RTS/CTS to IO18/19/20/21. Compare the physical header orientation to both diagrams. With power disconnected, check continuity, common ground and absence of connected supply rails. Verify compatible logic levels before mating. Use separate USB power, no motor or driver. First test ground and crossed TX/RX at 115200 8N1 without flow control. Then add crossed RTS/CTS, enable both ends and verify pause and resume. Record transmitted, received and missing sequence numbers over 1,000 frames in each direction. Repeat through independent resets. No electrical test or board purchase has occurred.
