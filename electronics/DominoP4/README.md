# Domino P4 keyed distribution

**Keep the assembly unpowered.** [System PDF](DominoP4.pdf) · [Parts](BOM.csv) · [Installed projects](../../docs/engineering/p4-board-inventory.md) · [FreeCAD](../../mechanical/domino-p4-electronics.FCStd)

## Head wiring

Open [HeadAKeyed](Head/OptionA/HeadAKeyed.kicad_pro). J202 and J203 take GH5 microphones on the 1.8 V domain. J204 takes the PH5 amplifier on the 5 V domain. Keep MIC_GND separate from AUDIO_RETURN. U201 carries the three playback signals across that boundary. The J19 and J20 drawing symbols identify J202 and J204 pin functions only.

1. Leave J201 disconnected. The JMISC source, 1.8 V breakout and cable remain unqualified. A 3.3 V USB audio interface cannot feed these contacts. A modeled cable does not authorize connection.
2. Verify [keyed loom continuity](continuity.csv) with the detached leads and both microphone selection straps. Prove inter-domain isolation separately. Leave J207 open pending a qualified UNO Q VIN cable. J206 directly feeds J207 even with no cable installed.
3. Use [three protected branches](Power/HeadFeed/harness.csv), [Power52](Power/Power52.csv) and [Panel51](Power/Panel51/harness.csv) together. Count overlapping rows once. S51.a feeds J206.2 and S52.a returns via J206.1. J51 feeds the separate display power board.

The system hierarchy contains functional host, media and drive reference circuits. These do not define fitted media or power wiring. Never use the barrel inlet, direct-drive path, USB hub or HDMI links from the reference sheets. Filter [mates.csv](mates.csv) by scope. Diagram-only links exist for fault injection.

## Required carrier configuration

Combine [RC03 command, data and fault wiring](Power/rc03.csv) with [Power52 external leads](Power/Power52.csv). From [the distribution baseline](Power/harness.csv) keep only the J415, J504 and J505 pairs. Use the protected input and startup wiring for J501 and J414. The rc03-legacy.csv schedule exists solely for regression testing. The system PDF, legacy distribution project, mechanical harness lengths and standalone checks also retain the earlier direct-drive configuration for comparison. **Never combine the two drive paths.**

1. Retain the J504 to J411 pair and J411 to J412 polarity crossover. J412.1 is return and J412.2 is fused positive. Disconnect both original J412 to J101 conductors from the Torso. Redirect the pair to [CUT01](Power/CutLoop/README.md) J601 and run its J602 pair to carrier J9. Connect J10 to Motor51 J701 pin for pin for the 5 V command. Feed J702 from J502 and J803 from the same protected distribution, reversing pin order on each pair as specified in Power52.csv. The only motor feed to Torso J101 comes from J703 pin for pin. RC U4 pin 6 senses the J10 command via R9 and R10. It cannot confirm K701 release or J703 voltage. A welded K701 leaves 12 V at U702 input when the command drops.
2. Remove the U2D2 driver and both J404 to J105 connections. **Fit only RC J8.2 to Torso J105.2. Leave both pin 1 cable cavities empty, with no crimp or conductor.** Route the data wire alongside the full-current J703.1 to J101.1 return. The two PCB pin 1 pads remain grounded locally. A separate thin return could carry motor current if the main return opened.
3. Connect CUT01 J603 to carrier J7. K602 closes this dry contact only while the station is enabled. Wire the panel using [panel.csv](Power/CutLoop/panel.csv). Wire sizing, protection, routing, assembly and physical tests remain outstanding.
4. Retain J505 to J13 to J205 and the servo leads. Follow the keyed wiring restrictions above.

**Bench only. No hot-plugging or live disconnection.** Isolate all supplies, including USB, and verify stored energy has discharged before handling any connector. CUT01 alone leaves logic powered. Verify the dedicated return and empty cavities with cables isolated. The shared return voltage drop shifts the TTL reference. A broken return or unpowered servo can still backfeed through data protection paths, host cables or grounded instruments. The copper model does not cover semiconductor conduction. Measure ground offset, signal margins and leakage across supply transitions before any motion qualification.

## Verification

Run `bash electronics/DominoP4/check_connectors.sh` from the project root with DOMINO_CHECK_DIR pointing to a private report directory and kicad-cli in PATH. The script checks the functional reference diagram separately from the RC03 installed circuit. RC03 still requires physical fault and load tests.

[Board population](board-population.csv) lists the 43 references on Torso, Power and HeadAKeyed in the hierarchy. The verifier compares all three against the independent project exports. Use the installed project list for the entire build. F401, F2 and F1 are functional aliases for F501, F502 and F503. J14, J15 and J16 map to J503, J505 and J504.

Use the merged RC03 and Power52 schedule above and [Power/Power.kicad_pro](Power/Power.kicad_pro) as the board project. J501 receives regulated external 12 V DC. J502 feeds J702 and J803. J804 feeds Pololu VIN at J414. J503 receives its 5 V output. J504 goes to J411. Route J412 through RC03 as described above. The archived direct connection used J101.2 positive. J505 goes to J13 then J205. Every power deck connector uses pin 1 positive and pin 2 return. Never connect the 12 V source to the 5 V branch or to USB. Keep the UNO Q on its separate USB-C supply.
