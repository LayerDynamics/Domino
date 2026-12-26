# P51 power integration study

Keep the assembly unpowered. This variant depends on new hardware. The installed Power sheet, existing harnesses and canonical assembly still describe the previous system.

Run `python3 -B tools/p4-power51.py` from the repository root with KiCad CLI and ngspice. The run directory holds the combined connection table, KiCad ERC and XML, original failure controls, model inputs and outputs. The runner rejects changes to the protected branches, duplicated supply destinations, opposite polarity, J8/J105 parallel returns, missing negative controls and divergent native pin assignments. The older `tools/p4-option-power.py` continues to test the original configuration.

## Wiring changes

1. Apply the [three protected branches](HeadFeed/README.md) fused split in place of J413. Use [Panel51 harness](Panel51/harness.csv) for the J801 inlet and protected J802 branches. Feed the keyed board and local panel buck from separate junction ports. Never parallel JSPI1 with J52. Keep the 200 mm DSI ribbon and the supplied 110 mm power lead separate.
2. Replace the direct J502.1 to J414.1 leg and the J10 pair to J101 with [Power51.csv](Power51.csv). Distribution at J502 requires rated junctions. J10 only drives the additional coil and isolated permissive. Keep J7 fault-only. The combined CSV covers power interconnects and the retained RC03 links. It excludes internal board connections and the outstanding enable logic.
3. Implement [startup gating](Startup51/README.md) and [motor conversion](Motor51/README.md) before loads are attached. The simulation assumes delayed demand, independent inhibit, healthy output and idle actuators. A direct connection to the UNO VIN or to a regulator that starts early invalidates it. The current model does not prove cutoff discharge or a hardware fault latch.
4. Use [Panel51](Panel51/README.md) as the native protection schematic. Confirm actual termination polarity, keyed guide, full insertion and removal. The power cable needs a guided release to keep the two leads clear of the ribbon.

## Qualification limits

* Verify the 4.41 A motor and 1.5 A audio case at the remote load. The complete local motor output pair including contacts is allocated 24 mΩ hot. A 50 mΩ pair fails. A 5.22 A motor sensitivity case exceeds the 4 A torso budget.
* [VIN154](HeadFeed/uno-vin.md) retains the 35.173 W head budget as a legacy dummy-load stress only. The following is the original assumption, not measured UNO Q consumption. Reserve 35.173 W at the head during the combined panel ramp. This conservatively holds the end-of-ramp load through the stress window. It assumes 25 W at 90% for the head, a 1 A panel plus charging of 471 µF at +20%, 5.1 V buck output, 80% conversion, 0.7 V branch loss and 10 mA auxiliary current. The Waveshare maximum and effective capacitance are unknown.
* Historical single-switch sensitivity only. Use [the two-switch head feed limits](Panel51/README.md) for the installed design. The original 120 mΩ head loop plus 45 mΩ U801 leaves 2.8 mV at 11.34 V input. Adding 1 mΩ fails. The earlier model assumed **90 mΩ maximum hot before U801**, including both conductors, fuse, holder, transitions and contacts. Allow 45 mΩ separately for the switch. Verify by four-wire measurement. The 90 mΩ case uses a 5.21 V motor corner and leaves approximately 105 mV at the head and 43 mV at the torso over the provisional 10.8 V floor. This resistance is a design requirement and remains unmeasured.
* Capture synchronized source and branch current, eFuse input/output, PG, motor and LCD voltage on instrumented dummy loads. Compare both 2 and 4 µs model runs to cold and warm starts, interrupted ramps and independent motor resets. Record hot contact drops, load onset, peak and duration, energy, ripple, overvoltage response, switch temperature and fuse coordination before connecting the real display or computer. Retain failed controls for early startup and high capacitance.

## Mechanical scope

Run tools/p4-power51.FCMacro in FreeCAD with P4_MODEL set to the saved keyed HeadA fit assembly and OP set to a new isolated output directory outside the checkout. It saves and reopens Power51.FCStd. The three envelopes reserve volume only. Existing loom solids remain for comparison. The upstream distribution, final boards, retention, cable guides, new wire routes and physical service slack still require installed geometry. Do not substitute this study for mechanical/domino-p4-electronics.FCStd.
