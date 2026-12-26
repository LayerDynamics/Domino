// Quiet seated-user preset for simulated hardware. All motion progresses on
// the device clock, including holding and returning after a client disconnect.
use super::*;
#[derive(Default, Clone, Serialize, Deserialize)]
pub(super) struct Gaze {
    seen: Vec<String>,
    pub(super) active: bool,
    trace: Vec<Value>,
    #[serde(default)]
    samples: Vec<(u64, i64)>,
    home: f64,
    since: u64,
    deadline: u64,
    phase: String,
}
impl Lab {
    fn phase(&mut self, phase: &str) {
        self.gaze.phase = phase.into();
        self.gaze.since = self.now;
        self.gaze.trace.push(json!({"event":phase,"ms":self.now,"pitch":self.axis.feedback(),"ticks":self.axis.feedback_ticks}));
    }
    pub(super) fn abort_gaze(&mut self) {
        if self.gaze.phase == "accepted" {
            self.phase("expired");
        }
        if self.gaze.active {
            self.gaze.active = false;
            self.axis.inhibit();
            self.phase("interrupted");
        }
    }
    pub(super) fn gaze_request(&mut self, v: &Value) -> R<Value> {
        let id = text(v, "id")?;
        if id.len() > 64 || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') {
            return Err("Invalid request ID".into());
        }
        if v["action"] == "eyes" {
            if self.gaze.seen.last().map(String::as_str) != Some(id)
                || self.gaze.phase != "accepted"
                || self.now >= self.gaze.deadline
            {
                return Err("Expired or duplicate eye acknowledgement".into());
            }
            self.phase("eyes_started");
            let home = self.axis.feedback();
            self.gaze.home = home;
            if v["enabled"] != true
                || !self.power
                || !self.link
                || self.motion.is_some()
                || self.available(16, "").is_err()
                || self.axis.fault
                || self.axis.stopped
                || (self.axis.target - home).abs() > 0.05
                || home + 12. > self.limits[1] as f64
            {
                self.phase("unavailable");
                self.phase("idle");
                return Ok(json!("unavailable"));
            }
            self.gaze.active = true;
            self.gaze.deadline = self.now + 30000;
            return Ok(json!("tracking"));
        }
        if self.gaze.seen.iter().any(|s| s == id) {
            return Ok(json!("duplicate"));
        }
        if v["version"] != 1
            || v["source"] != "desktop"
            || v["target"] != "seated_user"
            || v["quiet"] != true
            || v["intent"] != "attend"
        {
            return Err("Invalid quiet gaze envelope".into());
        }
        if self.gaze.active || self.gaze.phase == "accepted" && self.now < self.gaze.deadline {
            return Err("Gaze busy".into());
        }
        self.gaze.seen.push(id.into());
        if self.gaze.seen.len() > 128 {
            self.gaze.seen.remove(0);
        }
        self.gaze.trace.clear();
        self.gaze.samples.clear();
        self.phase("received");
        self.phase("accepted");
        self.gaze.deadline = self.now + 5000;
        Ok(json!("accepted"))
    }
    pub(super) fn gaze_tick(&mut self) -> bool {
        if self.gaze.phase == "accepted" && self.now >= self.gaze.deadline {
            self.phase("expired");
            return true;
        }
        if !self.gaze.active {
            return false;
        }
        if self.gaze.samples.last().map(|x| x.1) != Some(self.axis.feedback_ticks)
            && self.gaze.samples.len() < 256
        {
            self.gaze.samples.push((self.now, self.axis.feedback_ticks));
        }
        let elapsed = self.now.saturating_sub(self.gaze.since);
        if self.axis.fault || self.axis.stopped || self.now >= self.gaze.deadline {
            self.abort_gaze();
            return true;
        }
        let reached = (self.axis.feedback() - self.axis.target).abs() < 0.05;
        match self.gaze.phase.as_str() {
            "eyes_started" if elapsed >= 150 => {
                self.axis.command(self.gaze.home + 12.);
                self.phase("tilt_started")
            }
            "tilt_started" if reached => self.phase("settled"),
            "settled" if elapsed >= 700 => {
                self.axis.command(self.gaze.home);
                self.phase("returning")
            }
            "returning" if reached => {
                self.axis.inhibit();
                self.gaze.active = false;
                self.phase("idle")
            }
            _ => return false,
        }
        true
    }
}
