#[path = "../inference/mod.rs"]
mod inference;
use super::*;
impl Mind {
    // Preserve the existing memory schema and keep spontaneous decisions from
    // crowding out encounters. This is called once per real service wakeup.
    pub fn autonomous_step(&mut self, now: u64, draw: f64) {
        let energy = self.energy;
        let weights = self.weights(now);
        // Compare the same draw and social context with only explicit feedback removed.
        let mut neutral = self.clone();
        neutral
            .learning
            .preferences
            .values_mut()
            .for_each(|v| *v = 0);
        let baseline = neutral.weights(now);
        self.idle(now, draw);
        let detail = if self.mood == "resting" {
            format!("Rest · energy {energy}% → {}%", self.energy)
        } else {
            let index = MOODS.iter().position(|&m| m == self.mood).unwrap();
            let chance = 100. * weights[index] / weights.iter().sum::<f64>();
            let without = MOODS[inference::sample(baseline, draw)];
            let base_pct = 100. * baseline[index] / baseline.iter().sum::<f64>();
            format!(
                "{} · {chance:.1}% chance · energy {energy}% → {}% · same draw without feedback: {without} ({base_pct:.1}% chance of {})",
                self.mood, self.energy, self.mood
            )
        };
        let episodes = &mut self.learning.episodes;
        if episodes.iter().filter(|e| e.1 == "choice").count() >= 6 {
            if let Some(i) = episodes.iter().position(|e| e.1 == "choice") {
                episodes.remove(i);
            }
        }
        self.learning.record(now, "choice", &detail);
    }
    pub fn idle(&mut self, now: u64, draw: f64) {
        self.idle_events += 1;
        self.last_idle = now;
        let resting = self.mood == "resting";
        if self.energy < 25 || (resting && self.energy < 65) {
            self.mood = "resting".into();
            self.energy += 14;
        } else {
            let w = self.weights(now);
            let i = inference::sample(w, draw);
            self.mood = MOODS[i].into();
            self.energy -= if i == 0 { 4 } else { 9 };
        }
        if resting != (self.mood == "resting") {
            self.learning.record(now, "energy", &self.mood)
        }
    }
    pub fn apply(&mut self, cmd: &str, now: u64, accepted: bool) -> Result<Option<&'static str>> {
        if let Some(raw) = cmd.strip_prefix("shape-") {
            let id = raw.parse::<u16>()?;
            if id == 0 {
                return Err("Empty shape".into());
            }
            let key = id.to_string();
            let seen = self
                .learning
                .episodes
                .iter()
                .rev()
                .filter(|e| e.1 == "shape");
            if seen.clone().any(|e| e.0 > now) {
                return Ok(Some("stale"));
            }
            if seen
                .clone()
                .any(|e| e.2 == key && now.saturating_sub(e.0) < 7 * DAY)
            {
                return Ok(Some("familiar"));
            }
            if seen
                .clone()
                .next()
                .is_some_and(|e| now.saturating_sub(e.0) < 30)
            {
                return Ok(Some("cooldown"));
            }
            if seen.count() >= 16 {
                if let Some(i) = self.learning.episodes.iter().position(|e| e.1 == "shape") {
                    self.learning.episodes.remove(i);
                }
            }
            self.learning.record(now, "shape", &key);
            return Ok(Some("discovered"));
        }
        match cmd {
            "greet" if accepted => {
                self.learning.observe(now);
                self.greetings += 1;
                self.last_greeting = now;
                self.energy = (100).min(self.energy + 8);
                self.mood = "engaged".into();
            }
            "greet" | "status" => (),
            "quiet" | "resume" => self.quiet = cmd == "quiet",
            "forget-learning" => {
                self.learning = Learning::default();
                self.last_greeting = 0;
                return Ok(Some("cleared"));
            }
            _ => return self.learning.teach(cmd, now).map(Some),
        }
        Ok(None)
    }
}
