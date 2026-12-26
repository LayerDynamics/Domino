// Unpowered breakout fixture, 0.1 inch test headers for the four-wire sensor loom.
export default () => (
  <board width="20mm" height="16mm">
    <schematicsheet name="Continuity">
      <pinheader name="J1" pinCount={4} footprint="pinrow4" gender="male"
        pinLabels={["GND", "V33", "SDA", "SCL"]} pitch="2.54mm"
        pcbY={4} schX={-2} schY={0} schWidth={0.485} />
      <pinheader name="J2" pinCount={4} footprint="pinrow4" gender="male"
        pinLabels={["GND", "V33", "SDA", "SCL"]} pitch="2.54mm"
        pcbY={-4} schX={2} schY={0} schWidth={0.485} />
      <trace name="Return" from=".J1 > .pin1" to=".J2 > .pin1" />
      <trace name="Supply" from=".J1 > .pin2" to=".J2 > .pin2" />
      <trace name="Data" from=".J1 > .pin3" to=".J2 > .pin3" />
      <trace name="Clock" from=".J1 > .pin4" to=".J2 > .pin4" />
    </schematicsheet>
  </board>
)
