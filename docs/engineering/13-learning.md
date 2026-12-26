# DMO-13 · Learning from visits and expressions

**Historical implementation.** Use [DMO-14](14-native.md) for deployment. The old Python companion is now a test reference.

The owner confirmed visible, blinking matrix eyes on the physical UNO Q. This release changes the Linux service and desktop. The STM32 sketch stays at iteration 05. The companion writes only structured observations. The optional light input is an unconnected bench study.

## Experience model

The live record is /home/arduino/.local/state/domino/memory.json. The original version 1 fields remain intact. The learning section has its own schema and is created once. The board retains the pre-upgrade snapshot and earlier service code in ~/domino-r6/backup. Future installations need tests/reference/experience.py alongside companion.py on the board and desktop. Keep one writer. Stop the service before manually restoring a snapshot.

| Event | Meaning | Effect |
|---|---|---|
| Acknowledged greeting | Evidence of interaction | Updates energy, greeting count and recent engagement. Opens a visit if at least 900 seconds since the last visit start. |
| Visit | One time observation | Marks its UTC four-hour block once per calendar day. Same-day repetitions cannot create a multi-day routine. |
| More or Less | Explicit feedback on one idle expression | Adds or subtracts one step, bounded at ±5. A 30-second per-expression cooldown prevents rapid reinforcement. |
| Entry to or exit from rest | Energy transition | Retains the resulting mood. Mandatory rest overrides preferences. |
| Poll or failed greeting | No successful encounter | No visit or reinforcement. |

Idle choice uses relative weights. Calm starts at 100 minus curiosity. Looking around starts at curiosity. Play starts at 5 plus 2 per recent prior visit day up to 12 extra. A greeting within three minutes adds innate sociability. Three or more matching prior days in the previous 28 days add 6 per matching day capped at 30. Each expression weight is multiplied by 1.35 raised to its preference score. More therefore increases relative odds, without guaranteeing the next expression. A wink is part of playful mode. Personality cannot authorize motion or hardware access.

Exploring, settling in and familiar describe recent exposure with boundaries at two and seven prior visit days in the last 28 days. These labels can recede after a long absence. They do not imply recognition of a particular person. The clock uses UTC blocks, so local daylight changes may shift routine boundaries. Use accurate board time. The previous three greetings are retained as a total only. No prior visit dates were inferred.

The board stores the latest 64 episodes plus aggregate counters, scores and up to 28 visit-day entries. The app shows six recent entries in browser local time. Older dates outside the 28-day window carry no weight. Clear learned preferences and history resets this learning section and recent greeting influence. It keeps the lifetime greeting count, current mood, energy and innate traits. Backups are separate. No raw audio, images or chat text are stored.

## How to observe learning

1. Reload the desktop. Send a greeting. Check the visit counter and recent memories after a refresh.
2. Try More beside Looking around. The score increases. During several idle cycles curious looks should be more likely. Quiet mode and rest still take precedence over visible spontaneous activity.
3. Close the tab. Read the state with `adb -s "$ANDROID_SERIAL" shell '~/domino/companionctl status'`. Routine bonuses require three prior days in the same window, so a fourth-day interaction window can be anticipated without a new prompt.

Run `python3 -B -m unittest discover -s tests/reference`. Six growth tests use independent temporary profiles, including 400 generated days, saturation, retention, failed responses and feedback reversal. The live upgrade preserved 12 fields. The first spontaneous rest event and state survived service restart with matching file hashes. The Chrome check used live status and a simulated preference reply. No testing preferences were added to this profile. Real multi-day observation remains open.

## Environmental input study

Proposed parts are one [Adafruit 4162 VEML7700](https://www.adafruit.com/product/4162) and one matching four-conductor Qwiic cable. No purchase or sensor detection is assumed. This can observe a change of light without collecting room images. Desk illumination alone cannot establish presence, consent or sleep.

[Wiring worksheet](../../electronics/light_link.csv) follows [Arduino UNO Q QWIIC1](https://docs.arduino.cc/resources/datasheets/ABX00162-ABX00173-datasheet.pdf) and local Zephyr 1.1.0 PD13/PD12 routing. Use one host at a time. Check the 3.3 V supply, pull-ups, cable orientation and [0x10 address conflicts](https://learn.adafruit.com/i2c-addresses/the-list) before connection. For the custom board the alternate host is RP2350B I2C0. The [Vishay datasheet](https://www.vishay.com/docs/84286/veml7700.pdf) describes register 0x04. The [offline filter](../../electronics/light_filter.py) expects low byte first at constant gain and integration settings. Run `python3 -B electronics/light_filter.py`. Three consecutive qualified samples five seconds apart are required. An empty or saturated reading interrupts confirmation. The example thresholds are synthetic counts, not lux. No live bus access or writes to learning memory.

Print the board gauge (archived light-gauge.stl) and compare 0.25 mm (archived light-tray-25.stl) and 0.50 mm (archived light-tray-50.stl) side clearances at 100% scale. The open ends allow cable access. The gauge omits connector detail. These are loose dimensional samples without retention. Check against the actual board before installing it. Locate it away from matrix illumination. Compare matrix dark and bright at constant room lighting, then collect distinct lamp-off and lamp-on distributions before choosing thresholds. If the two distributions overlap, change placement or shielding. Test offline before accepting any environmental observation into memory.
