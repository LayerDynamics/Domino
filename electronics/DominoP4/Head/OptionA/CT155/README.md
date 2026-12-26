# CT155 · 12 V input monitoring and protected JSPI feed

Open **CT155.kicad_pro** with KiCad 10 and the local Sensor library. See the [installation and electrical limits](../J207.md) and the [actual current path](../current.csv). Keep disconnected.

The stepped outline spans −29 to 32 mm in X and −9.5 to 48 mm in Y. The two-layer 1.6 mm stack specifies 70 µm copper on both faces. W155 is the factory-installed 1 mm copper primary. Pass the primary through the LEM core once before soldering it into the PCB. The factory cable stays outside the core and plugs into J156 without being cut. The original LEM STEP and the RPW package are separate from the drawing-derived ESQ and buck geometry. Keep contacts and fit on hold.

## Analog interface

J155 is a top-entry JST BM05B-SRSS-TB with SHR-05V-S housing. Contact
numbering starts at the pin-one mark, increasing along +X in the export.
The five-position key prevents insertion of the four-position J208 plug.
Do not wire the unused fifth position.

| Pin | Net | Purpose |
| --- | --- | --- |
| 1 | MON_3V3 | UNO Q JANALOG.4 supply |
| 2 | ADC_GND | JANALOG.6 signal ground |
| 3 | ADC_A2 | JANALOG.11 current output |
| 4 | ADC_A3 | JANALOG.12 reference output |
| 5 | NC | Unpopulated harness contact |

The sensor's OCD output also ends locally, independently of J155.5.
CT155 also carries the JSPI supply, timer and supervisor. The Hall measurement is independent of U161 current limiting. Q165–Q167 latch both enables off on a post-switch supervisor trip. R179 isolates the 47 nF dVdt capacitor. The updated circuit still fails fast fault and load-step checks. Do not energize. Use [the VIN qualification guide](../../../Power/HeadFeed/uno-vin.md)
for the calibration and uncertainty requirements. Verify the connector
pair, conductor fit, hot load and calibrated transfer on hardware before use.

## Drawing and model provenance

The [LEM HO 6-P/SP33 drawing](https://www.lem.com/sites/default/files/products_datasheets/ho-p-sp-33-series-v4.pdf#page=14)
defines the pin functions, aperture, current arrow and filter capacitors.
The footprint uses the additional precision of the [manufacturer's 3D archive](https://www.lem.com/sites/default/files/3d_drawing/64.54.09.033.0_20140304.zip)
for the retention centers. HO-P-SP33.step is the original STP member
with its unmodified model coordinates. SHA-256
`3e0df00af5d5e558bc01a57439eb8fdbae89d32fe9e820f520a69b840258a3c7`.
The model offset is in Sensor.pretty/HO6_P_SP33.kicad_mod.
