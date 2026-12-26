use super::*;
#[derive(Serialize, Deserialize, Clone)]
pub struct Servo {
    pub target: f64,
    pub speed: i64,
    pub offset: i64,
    shaft: f64,
    pub feedback_ticks: i64,
    pub jammed: bool,
    pub fault: bool,
    pub stopped: bool,
    pub enabled: bool,
    blocked_ms: u64,
}
impl Default for Servo {
    fn default() -> Self {
        Self {
            target: 90.,
            shaft: 90.,
            feedback_ticks: 900,
            offset: 0,
            speed: 60,
            jammed: false,
            fault: false,
            stopped: false,
            enabled: false,
            blocked_ms: 0,
        }
    }
}
impl Joint for Servo {
    fn command(&mut self, degrees: f64) {
        self.target = degrees;
        self.enabled = true;
    }
    fn feedback(&self) -> f64 {
        self.feedback_ticks as f64 / 10. - self.offset as f64
    }
    fn inhibit(&mut self) {
        self.enabled = false;
        self.target = self.feedback();
        self.blocked_ms = 0;
    }
}
impl Servo {
    pub fn step(&mut self, elapsed: u64) -> bool {
        if !self.enabled || self.fault {
            return false;
        }
        let remaining = self.target + self.offset as f64 - self.shaft;
        if remaining.abs() < 0.00001 {
            return false;
        }
        if self.jammed {
            self.blocked_ms += elapsed;
            if self.blocked_ms >= 350 {
                self.fault = true;
                self.inhibit();
                return true;
            }
            return false;
        }
        self.blocked_ms = 0;
        let span = self.speed as f64 * elapsed as f64 / 1000.;
        self.shaft += remaining.clamp(-span, span);
        self.feedback_ticks = (self.shaft * 10.).round() as i64;
        remaining.abs() <= span
    }
}
