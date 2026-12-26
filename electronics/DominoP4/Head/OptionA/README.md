# HeadA engineering revision · do not energize

**HeadA is superseded and unsafe. Its microphone plugs fit the 5 V amplifier port.**

Open HeadAKeyed.kicad_pro independently. The [current assembly](../../../../mechanical/domino-p4-electronics.FCStd) uses HeadAKeyed in place of Head. Panel51 supplies display power separately. Keep the [J207 stock feed](J207.md) disconnected until qualification. HeadAKeyed.csv lists design values including mounting holes, not purchase approvals.

|Port|Pin order from 1|Requirement|
|---|---|---|
|J201 PH6|1.8 V, MIC_GND, BCLK, capture, WS, playback|Proposed JMISC signals 46, 52, 48, 50 respectively. Verify header breakout supply and return first. Never mate a legacy source.|
|J202 / J203 GH5|1.8 V, MIC_GND, BCLK, capture, WS|Opposite L/R straps mandatory on shared data|
|J204 PH5|5 V, AUDIO_RETURN, BCLK, WS, playback|PHR-5 only. Microphones require GHR-05V-S. Check wrong plugs unpowered before use.|
|J205 PH2|Fused audio 5 V, AUDIO_RETURN|J505 via F503. Keep isolated from MIC_GND.|
|J206 screw / J207 XT30PW-F|VIN_RETURN, HF01_12V|Protected 12 V input and stock XT30 output to CT155. The 5 V converter and eFuse are on CT155.|

U201 crosses the three playback signals into the amplifier domain. Prove 48 kHz WS and 3.072 MHz BCLK under simultaneous capture and playback with both data lanes scoped. See ../mi2s0 for offline overlay checks. Verify microphone current allowance and actual input thresholds.

Before replacing HeadHub or the USB audio interface, verify both ends of the new microphone leads, provide a protected display supply, coordinate FH fuse and connector ratings, check USB backfeed and inrush, and fit terminated leads through the full sweep. No J13 power injection. The existing motion comparison retains the old harness to detect envelope regressions.

Run from the repository root with a fresh external output directory.

```sh
python3 -B tools/p4-duplex.py
python3 -B tools/p4-option-power.py --head electronics/DominoP4/Head/OptionA/HeadAKeyed.kicad_sch --out "$HOME/.domino/head-a-power"
```

For a board-only fit, set OP to a new absolute directory outside the checkout and run the following commands.

```sh
python3 -B tools/p4.py view keyed
kicad-cli pcb export step --user-origin 100x100mm --subst-models -o "$OP/candidate.step" electronics/DominoP4/Head/OptionA/HeadAKeyed.kicad_pcb
```

Run tools/p4-head-option-a.FCMacro with freecadcmd from the project root. The terminal model is nominal. This trial does not establish screwdriver access or lead fit.

The keyed revision uses BM05B-GHS-TBT (1.25 mm) for both microphone inputs and B5B-PH-K (2.00 mm) for amplifier output. Reject PH5 microphone leads. Cable assemblies, remote microphone mates and pin order remain unqualified. Validate continuity with all supplies disconnected. Check both directions of wrong insertion without force.

The two microphone leads include estimated 9.5 × 4 × 4.95 mm outboard clearance volumes. They start at the header face and enclose the old cable ends. Verify latch travel, insertion depth, service slack and pin continuity with terminated samples. The legacy USB interface and its leads remain in the fit comparison.

## J206 and J51 voltage measurement

The [UNO Q datasheet §9.7](https://docs.arduino.cc/resources/datasheets/ABX00162-ABX00173-datasheet.pdf#page=29) assigns JANALOG 9 and 10 to A0/PA4 and A1/PA5. These are direct 3.3 V ADC inputs. The [Media Carrier drawing](https://docs.arduino.cc/resources/schematics/ASX00083-schematics.pdf) shows no PA4 or PA5 connection. Check continuity and actual pin configuration before fitting. See [sense.csv](sense.csv) for individual wires.

J208 uses the UNO's IOREF output on pin 2 and GND on pin 6. IOREF mirrors PWR_3P3V. Never drive IOREF externally. Confirm available current and unpowered leakage before use. Keep J208 separate from Qwiic despite its matching shell. J53 to J209 is a straight pair, protected at the Panel51 end. Keep both input returns independent of ADC_GND. Compare TP201 to TP202 at J206 and TP51 to TP52 at J51. These measure incoming supplies, upstream of the display fuse and regulator.

Each [INA500C](https://www.ti.com/lit/ds/symlink/ina500.pdf) has two external 100 kΩ series resistors. Nominal differential gain is 420/(1680+100), or 0.23596. At 12.66 V the ideal output is 2.987 V. A 2.2 kΩ and 10 nF output filter gives a 22 µs time constant. Each sensor has 100 nF local bypass. Input resistors limit fault current. They do not guarantee safe ADC levels during supply faults or loss of UNO power.

Keep procurement and energization on hold. Confirm actual header and crimp fit, polarity, service slack, bend limits, power sequencing, fault injection and two-point calibration against measured VREF+ on both channels. Compare installed hot and aged loads against independent instruments. Use a scope for short transients. The UHP-200-12 remains subject to loaded voltage and thermal qualification.

## ADC73 current channel

See [CT155 wiring, calibration and limitations](../../Power/HeadFeed/uno-vin.md). The saved assembly contains [CT155](CT155/README.md) and its nominal harness. See the [independent bench comparison](../../Power/HeadFeed/ct155.md). Keep J207 electrically disconnected until physical qualification.
