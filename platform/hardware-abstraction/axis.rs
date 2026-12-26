// Implementations accept a setpoint. Readback always comes from the sensor.
pub trait Joint {
    fn command(&mut self, degrees: f64);
    fn feedback(&self) -> f64;
    fn inhibit(&mut self);
}
