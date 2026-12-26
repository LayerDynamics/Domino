# UNO Q VIN and simultaneous load qualification

**Physical acceptance open.** Preserve 12 A total, the independent 4 A branches,
the existing 920 Ω current setting, 21.3358 mA minimum current reserve,
the 12.66 V ceiling, the 204 mΩ aged path and the 2.30 mΩ common trunk.
Do not apply the 25 W converter-output fixture stimulus to an UNO Q.

## Load definitions

[Arduino schematic p22](https://docs.arduino.cc/resources/schematics/ABX00162-schematics.pdf#page=22)
identifies D2802 and U2803. The [TI device table](https://www.ti.com/lit/ds/symlink/lmr51440.pdf#page=3)
rates LMR51440SDRRR at 4 A continuous. At nominal 5 V the converter-output
comparison is 20 W before the output OR diode. This neither guarantees 20 W
from the assembled UNO nor limits VIN input watts to 20. The 5 V rail is
shared with USB, as shown in the [UNO Q power input table](https://docs.arduino.cc/resources/datasheets/ABX00162-ABX00173-datasheet.pdf#page=10).
No maximum VIN current is specified there. HeadAKeyed has voltage sensing,
without a calibrated series current shunt at J206.

Run `python3 -B tools/p4-uno-vin.py`. At the existing supply floor and with
90% conversion after the diode, the 20 W output case models 11.5055 A total.
The model normalizes that case to 20 W including the 0.5% increment. The
separate 21.2 W plus 0.5% at 80% conversion case is an adverse sensitivity,
not a permitted continuous rating. It gives 11.9516 A with 45.6358 mA reserve.
Neither is a power measurement. Motor demand is 5.22 A, and a 4.95 A fixture
step is independent of compute and display power.

## Retained overload control

The previous 25 W plus 0.5% converter-output stress exceeds the nominal
continuous converter rating. Retain it separately on an electronic load.
The original simulation at 11.974575 V still rejects 12.0836 A total.
At 12.30 V the high-capacitance case meets total current but misses the head guard.
At 12.35 V both tested capacitor cases meet both limits, with 11.828 A total
and at least 35.8458 mA reserve. This is conditional on the source and model.

Use `python3 -B electronics/DominoP4/Power/Panel51/check.py --stress25 --j3 LOW HIGH SHARED_MOHM PEAK_A`
to check the additional source window. Include uncertainty, temperature, ripple,
and load-release extrema. A basic split check without --stress25 cannot qualify
this fixture. Keep the installed UHP-200-12 on hold for this case. Under the
existing ±1.75% plus ±120 mV model, the required minimum setpoint is 12.6921 V
while the maximum is 12.3243 V. No trim satisfies both. Do not raise the trim
to chase the floor. Require a verified supply envelope or a revised power path
before accepting the extra stress case.

## Actual input measurement

Use a protected low-voltage bench and independent calibrated current and
voltage acquisition at the UNO VIN connection. Exclude USB VBUS and external
5V_SYS contributions, verify polarity and avoid energizing the unqualified
mains assembly. Do not substitute an ADC voltage or USB input reading.
Record the board revision, accessories, calibration, bandwidth, workload,
temperature and alternate supply isolation. Capture boot, idle, intended
peak compute, camera, audio and display work separately. Save simultaneous
loaded samples for at least 100 ms per interval, no more than 2 µs apart
to resolve the modeled 10 µs edge. Retain the full startup and repeat captures.

```csv
unit,workload,source,time_us,vin_v,vin_a,unc_v,unc_a
```

Use source `vin_only`, elapsed microseconds and positive absolute uncertainties
in volts and amperes. Run `python3 -B tools/p4-uno-vin.py --trace FILE.csv`.
This integrates simultaneous sample products and reports sampled peak and
upper uncertainty. The declared source is an operator attestation. The CSV
cannot prove isolation or capture peaks outside instrument bandwidth.
Independently record synchronized split, total and head current for protection
acceptance. Never infer complete branch current from the UNO trace alone.

## Published workload measurements and ADC73 harness

[Geerling's measurements](https://forum.arduino.cc/t/what-is-the-power-consumption-of-the-arduino-uno-q/1408753/17)
with Wi-Fi and no peripherals were 0.5 W idle, 1.9 W matrix stress, 2.5 W
Geekbench multicore and 3.5 W HPL at the AC input of a USB-C supply.
Keep these as workload references. The VIN converter is outside that path.
[Arduino's power guidance](https://docs.arduino.cc/tutorials/uno-q/power-specification)
sizes VIN from the 5 V budget. The diode-drop test currents in the datasheet
are imposed loads. Neither gives a Domino VIN peak.

CT155 is a permanent harness design on HOLD. See [loop](../../Head/OptionA/current.csv)
and [secondary wiring](../../Head/OptionA/sense.csv). Route the formed W155 positive primary
through the aperture once. The factory XT30 lead stays intact. JSPI.6 is
the dedicated power return from the regulated JSPI.2 feed. Keep the
JANALOG.6 splice for the ADC return only. The 12 V pre-converter current
is not the UNO VIN current. Do not submit this trace as a VIN-only capture.
Use local 47 nF supply, 4.7 nF signal and 47 nF reference capacitors per
[LEM p14](https://www.lem.com/sites/default/files/products_datasheets/ho-p-sp-33-series-v4.pdf#page=14).
Leave OCD open. Preserve independent cutoff. This addition needs mechanical
support for the sensor and capacitors, qualified wire terminations, header
ownership, installed clearance and physical testing before use. The 8 mm aperture receives only W155.

For synchronized externally acquired data replace vin_a in the trace header
with a2_v,a3_v. Supply measured differential zero in V and gain in V/A
to python3 -B tools/p4-uno-vin.py --trace capture.csv --adc73 ZERO GAIN.
A2 minus A3 cancels reference shift. At nominal 0.07667 V/A the initial
±7 mV offset alone corresponds to ±91.3 mA. Calibrate with zero primary
current and a known load, characterize drift, bandwidth and channel skew,
and include them in unc_a. Never certify the 21.3358 mA reserve with raw
samples. Use the simultaneous J156 differential voltage for converter-input watts.
A0 is upstream and needs measured harness loss correction for that use.

The additional 0.150 W converter-output allowance includes 82.5 mW nominal
rail consumption at the sensor's maximum 25 mA. Verify 3.3 V rail capacity,
conversion loss and startup separately. The 25.15 W case is fixture-only.
