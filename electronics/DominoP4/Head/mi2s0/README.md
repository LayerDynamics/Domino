# UNO Q native audio bench candidate

**Offline only. Leave the existing boot tree and sketch intact.** This overlay adds Qualcomm primary MI2S endpoints for the passive microphone pair and stereo amplifier. Verify the unloaded carrier with a logic analyzer before mating J201. A software merge cannot establish driver binding, electrical direction, timing or duplex operation.

From the project root run the following read-only test with the UNO Q connected over USB. Install host dtc, fdtoverlay, fdtput and adb first.

```sh
python3 -B electronics/DominoP4/Head/mi2s0/verify.py "$ANDROID_SERIAL" \
  "$HOME/.domino/mi2s0/$(date +%Y%m%d-%H%M%S)"
```

The test snapshots the running tree and two installed carrier variants. It adds the Waveshare five-inch overlay to each carrier base, merges the audio overlay separately onto each tree, verifies prior properties, checks pin ownership and rejects a shared SD0 fault. The output contains device-specific properties. Keep it private.

| JMISC | J201 | Intended direction at UNO Q |
|---|---|---|
| 46 | 3 | BCLK out at 3.072 MHz |
| 48 | 5 | Word select out at 48 kHz |
| 50 | 6 | SD0 playback out through amplifier isolation |
| 52 | 4 | SD1 microphone capture in |

The [Arduino carrier manual](https://docs.arduino.cc/resources/datasheets/ASX00083-datasheet.pdf#page=19) defines the 1.8 V lines. SD0 and SD1 directions above are the proposed Q6 configuration. Confirm the physical mapping and TLMM handoff to LPASS GPIO 6–9. Keep the audio return isolated from the host return. Verify microphone supply and signal levels separately.

## Driver dependency

On UNO Q kernel 7.2.11-arduino1+ package 7.2.11-gf56a3e0c99c6-1 the active tree has secondary HDMI playback alongside codec routes. Neither primary backend is present. The installed SM8250 startup selects the primary clock for playback at 3.072 MHz and its backend fixup selects 32-bit playback. Capture bypasses that specific branch. The installed snd_q6dsp_common primary format masks are 0x444 for playback and 0x44 for capture. S32_LE is absent from capture. S24_LE has 24 valid bits and may use 32 physical bits. Do not assume the serial slot width from memory packing. The [Q6 AFE driver](https://github.com/gregkh/linux/blob/v7.2.11/sound/soc/qcom/qdsp6/q6afe-dai.c) uses params_width for the I2S configuration. Arduino's installed driver differs from [upstream](https://github.com/gregkh/linux/blob/v7.2.11/sound/soc/qcom/sm8250.c).

Before acceptance, confirm the kernel supports symmetric 32-bit slots on both primary backends and correct shared clock ownership, including capture first, playback first and either stream stopping. If it cannot, a matching Arduino kernel driver change is required. Confirm routing, actual wire direction, 64 clocks per stereo frame, left/right separation, simultaneous known playback and stereo capture, XRUN counts and original DSI, USB and codec behavior. Capture must use a known fixture signal. Never infer JMISC operation from MultiMedia frontend capabilities.
