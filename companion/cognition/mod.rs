use super::*;
impl Mind {
    pub(super) fn history(&self, now: u64) -> (i32, i32) {
        let day = now / DAY;
        let mut days = 0;
        let mut matches = 0;
        for (&d, blocks) in &self.learning.days {
            if d < day && day - d <= 28 {
                days += 1;
                if blocks.contains(&(now % DAY / 14400)) {
                    matches += 1
                }
            }
        }
        (days, matches)
    }
    pub(super) fn discoveries(&self, now: u64) -> usize {
        self.learning
            .episodes
            .iter()
            .filter(|(t, k, _)| k == "shape" && *t <= now && now - *t < 7 * DAY)
            .count()
    }
    pub(super) fn weights(&self, now: u64) -> [f64; 3] {
        let (days, matches) = self.history(now);
        let recent =
            self.greetings > 0 && now >= self.last_greeting && now - self.last_greeting < 180;
        let play = 5
            + if recent { self.sociability } else { 0 }
            + if matches >= 3 {
                (matches * 6).min(30)
            } else {
                0
            }
            + (days * 2).min(12);
        let w = [
            100 - self.curiosity,
            self.curiosity + (self.discoveries(now).min(6) as i32) * 5,
            play,
        ];
        std::array::from_fn(|i| {
            ((w[i] as f64) * 1.35_f64.powi(self.learning.preferences[MOODS[i]]) * 1000.).round()
                / 1000.
        })
    }
}
