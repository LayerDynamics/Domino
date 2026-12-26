#[path = "../behavior/mod.rs"]
mod behavior;
#[path = "../cognition/mod.rs"]
mod cognition;
#[path = "../expression/mod.rs"]
mod expression;
use crate::Result;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::BTreeMap;

pub const MOODS: [&str; 3] = ["calm", "curious", "playful"];
const DAY: u64 = 86400;
type Scores = BTreeMap<String, i32>;
type Episode = (u64, String, String);

#[derive(Serialize, Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Learning {
    schema: u8,
    days: BTreeMap<u64, Vec<u64>>,
    episodes: Vec<Episode>,
    preferences: Scores,
    last_feedback: BTreeMap<String, u64>,
    encounters: u64,
    feedback: u64,
    last_encounter: Option<u64>,
}
impl Default for Learning {
    fn default() -> Self {
        Self {
            schema: 1,
            days: BTreeMap::new(),
            episodes: vec![],
            preferences: MOODS.map(|k| (k.to_string(), 0)).into(),
            last_feedback: BTreeMap::new(),
            encounters: 0,
            feedback: 0,
            last_encounter: None,
        }
    }
}
impl Learning {
    fn record(&mut self, now: u64, kind: &str, detail: &str) {
        self.episodes.push((now, kind.into(), detail.into()));
        // Shape recognition consults this same history for seven days.
        // Frequent energy transitions must not evict unexpired discoveries.
        while self.episodes.len() > 64 {
            let oldest = self
                .episodes
                .iter()
                .position(|(t, kind, _)| kind != "shape" || now.saturating_sub(*t) >= 7 * DAY)
                .unwrap_or(0);
            self.episodes.remove(oldest);
        }
    }
    fn observe(&mut self, now: u64) {
        if self
            .last_encounter
            .is_some_and(|t| now.saturating_sub(t) < 900)
        {
            return;
        }
        self.last_encounter = Some(now);
        self.encounters += 1;
        let list = self.days.entry(now / DAY).or_default();
        let block = now % DAY / 14400;
        if !list.contains(&block) {
            list.push(block)
        }
        while self.days.len() > 28 {
            self.days.pop_first();
        }
        self.record(now, "met", "greeting");
    }
    fn teach(&mut self, cmd: &str, now: u64) -> Result<&'static str> {
        let (dir, key) = cmd.split_once('-').ok_or("bad feedback")?;
        if !MOODS.contains(&key) {
            return Err("unknown expression".into());
        }
        let delta = match dir {
            "more" => 1,
            "less" => -1,
            _ => return Err("unknown feedback".into()),
        };
        if self
            .last_feedback
            .get(key)
            .is_some_and(|&t| now.saturating_sub(t) < 30)
        {
            return Ok("cooldown");
        }
        let score = self.preferences.get_mut(key).ok_or("missing preference")?;
        if (*score + delta).abs() > 5 {
            return Ok("limit");
        }
        *score += delta;
        self.last_feedback.insert(key.into(), now);
        self.feedback += 1;
        self.record(now, "feedback", cmd);
        Ok("saved")
    }
}

#[derive(Serialize, Deserialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Mind {
    version: u8,
    curiosity: i32,
    sociability: i32,
    greetings: u64,
    idle_events: u64,
    energy: i32,
    mood: String,
    quiet: bool,
    last_greeting: u64,
    last_idle: u64,
    last_signal: u64,
    created: u64,
    #[serde(default)]
    learning: Learning,
}
impl Mind {
    pub fn new(now: u64, seed: u64) -> Self {
        Self {
            version: 1,
            curiosity: 35 + (seed % 46) as i32,
            sociability: 30 + ((seed / 46) % 46) as i32,
            greetings: 0,
            idle_events: 0,
            energy: 70,
            mood: "awake".into(),
            quiet: false,
            last_greeting: 0,
            last_idle: 0,
            last_signal: 0,
            created: now,
            learning: Learning::default(),
        }
    }
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        let s: Self = serde_json::from_slice(bytes)?;
        if s.version != 1
            || s.learning.schema != 1
            || ![s.energy, s.curiosity, s.sociability]
                .iter()
                .all(|n| (0..=100).contains(n))
            || !MOODS.iter().all(|&k| {
                s.learning
                    .preferences
                    .get(k)
                    .is_some_and(|v| (-5..=5).contains(v))
            })
        {
            return Err("unsupported or invalid memory, refusing to overwrite".into());
        }
        Ok(s)
    }
    pub fn view(&self, now: u64) -> Value {
        let mut public = json!(self);
        public.as_object_mut().unwrap().remove("learning");
        let m = &self.learning;
        let (days, matches) = self.history(now);
        let [a, b, c] = self.weights(now);
        public["decisions"] = json!(m
            .episodes
            .iter()
            .filter(|e| e.1 == "choice")
            .collect::<Vec<_>>());
        let mut recent = m
            .episodes
            .iter()
            .rev()
            .filter(|e| e.1 != "choice")
            .take(6)
            .collect::<Vec<_>>();
        recent.reverse();
        public["profile"] = json!({"weights":{"calm":a,"curious":b,"playful":c},"matching_days":matches,
 "familiar":matches>=3,"stage":if days>=7{"familiar"}else if days>=2{"settling in"}else{"exploring"},
 "preferences":m.preferences,"encounters":m.encounters,"feedback":m.feedback,
 "episodes":recent});
        public
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn invalid_memory() {
        let mut v = json!(Mind::new(0, 7));
        for key in ["version", "energy", "sociability"] {
            let mut copy = v.clone();
            copy[key] = json!(200);
            assert!(Mind::parse(copy.to_string().as_bytes()).is_err());
        }
        v["learning"]["schema"] = json!(2);
        assert!(Mind::parse(v.to_string().as_bytes()).is_err());
    }
    #[test]
    fn rounds_and_reverses() {
        let mut s = Mind::new(10, 32);
        let before = s.weights(10)[2];
        for i in 0..6 {
            s.apply("more-playful", 100 * i, false).unwrap();
        }
        assert_eq!(s.learning.feedback, 5);
        assert!(s.weights(10)[2] > before);
        assert_eq!(
            s.apply("less-playful", 401, false).unwrap(),
            Some("cooldown")
        );
        s.apply("less-playful", 601, false).unwrap();
        assert_eq!(s.learning.preferences["playful"], 4);
        assert_eq!(
            json!(Mind::parse(&serde_json::to_vec(&s).unwrap()).unwrap()),
            json!(s)
        );
    }
    #[test]
    fn novel_shapes() {
        for seed in [7, 15, 23, 39, 75] {
            let original = Mind::new(1, seed);
            let mut learned = original.clone();
            for id in 1..=6 {
                let time = id * 31;
                let cmd = format!("shape-{id}");
                assert_eq!(
                    learned.apply(&cmd, time, false).unwrap(),
                    Some("discovered")
                );
                assert_eq!(
                    learned.apply(&cmd, time + 1, false).unwrap(),
                    Some("familiar")
                );
            }
            let learned = Mind::parse(&serde_json::to_vec(&learned).unwrap()).unwrap();
            let distribution = |m: &Mind| {
                (0..1000)
                    .filter(|i| {
                        let mut s = m.clone();
                        s.idle(300, *i as f64 / 1000.);
                        s.mood == "curious"
                    })
                    .count()
            };
            let a = distribution(&original);
            let b = distribution(&learned);
            assert!(b > a);
            println!("seed {seed}: curious choices {a} vs {b}");
            assert_eq!(learned.weights(8 * DAY), original.weights(8 * DAY));
        }
    }
    #[test]
    fn rollback_rejects_stale_shapes() {
        let mut s = Mind::new(0, 15);
        s.apply("shape-93", 100, false).unwrap();
        let original = serde_json::to_vec(&s).unwrap();
        for cmd in ["shape-93", "shape-95"] {
            assert_eq!(s.apply(cmd, 90, false).unwrap(), Some("stale"));
            assert_eq!(s.discoveries(90), 0);
            assert_eq!(serde_json::to_vec(&s).unwrap(), original);
        }
        assert_eq!(s.apply("shape-93", 100, false).unwrap(), Some("familiar"));
        assert_eq!(s.apply("shape-95", 129, false).unwrap(), Some("cooldown"));
        assert_eq!(s.apply("shape-95", 130, false).unwrap(), Some("discovered"));
    }
    #[test]
    fn silhouette_survives_idle_history() {
        let mut s = Mind::new(0, 15);
        assert_eq!(s.apply("shape-93", 60, false).unwrap(), Some("discovered"));
        for tick in 2..=1440 {
            s.autonomous_step(tick * 60, 0.6);
            if tick % 60 == 0 {
                s = Mind::parse(&serde_json::to_vec(&s).unwrap()).unwrap();
            }
            assert!(s.learning.episodes.len() <= 64);
        }
        assert_eq!(
            s.apply("shape-93", DAY + 60, false).unwrap(),
            Some("familiar")
        );
        assert_eq!(s.discoveries(DAY + 60), 1);
        assert_eq!(s.discoveries(7 * DAY + 60), 0);
        assert_eq!(
            s.apply("shape-93", 7 * DAY + 60, false).unwrap(),
            Some("discovered")
        );
        s.apply("forget-learning", 7 * DAY + 61, false).unwrap();
        assert_eq!(s.discoveries(7 * DAY + 62), 0);
    }
    #[test]
    fn decisions_survive_repeated_restarts() {
        let mut s = Mind::new(0, 15);
        for day in 0..9 {
            let t = day * DAY + 1200;
            for delta in [0, 0, 60] {
                s.apply("greet", t + delta, true).unwrap();
            }
            let stage = match day {
                0 | 1 => "exploring",
                2..=6 => "settling in",
                _ => "familiar",
            };
            assert_eq!(s.view(t)["profile"]["stage"], stage);
            assert_eq!(s.learning.encounters, day + 1);
            for i in 1..=20 {
                s.autonomous_step(t + i * 60, 0.4)
            }
            s = Mind::parse(&serde_json::to_vec(&s).unwrap()).unwrap();
            let v = s.view(t + 1300);
            assert_eq!(v["decisions"].as_array().unwrap().len(), 6);
            assert_eq!(v["decisions"][5][0], t + 1200);
            println!(
                "day {day}: stage={stage} encounters={} idle={} last={}",
                s.learning.encounters, s.idle_events, v["decisions"][5][2]
            );
        }
        let t = 9 * DAY + 1200;
        assert!(s.weights(t)[2] > s.weights(t + 14400)[2]);
        s.apply("forget-learning", t, true).unwrap();
        assert_eq!(s.view(t)["decisions"], json!([]));
        assert_eq!(s.view(t)["profile"]["stage"], "exploring");
    }
    #[test]
    fn routine_and_retention() {
        let mut s = Mind::new(0, 32);
        for day in 0..400 {
            for t in [0, 60, 300] {
                s.apply("greet", day * DAY + t, true).unwrap();
            }
        }
        assert_eq!(s.learning.encounters, 400);
        assert_eq!(s.learning.days.len(), 28);
        assert_eq!(s.learning.episodes.len(), 64);
        assert_eq!(s.history(400 * DAY), (28, 28));
        assert_eq!(s.history(430 * DAY), (0, 0));
        s.apply("forget-learning", 431 * DAY, false).unwrap();
        assert_eq!(s.learning.encounters, 0);
        assert_eq!(s.greetings, 1200);
    }
    #[test]
    fn no_false_learning() {
        let mut s = Mind::new(0, 0);
        let old = json!(s);
        for cmd in ["status", "greet"] {
            s.apply(cmd, 30, false).unwrap();
        }
        assert!(s.apply("more-invalid", 30, false).is_err());
        assert_eq!(old, json!(s));
    }
    #[test]
    fn rest_and_mode() {
        let mut s = Mind::new(0, 7);
        s.apply("quiet", 1, false).unwrap();
        for n in 0..1000 {
            s.idle(n, 0.5);
            assert!(s.energy <= 100 && s.energy >= 0);
            assert_eq!(s.mode(), 5);
        }
        assert!(!s.learning.episodes.is_empty());
        s.apply("resume", 2000, false).unwrap();
        assert_ne!(s.mode(), 5);
    }
    #[test]
    #[ignore = "Run with the generated Python reference trace"]
    fn reference_trace() {
        let data = std::env::var("DOMINO_TRACE").expect("Set DOMINO_TRACE");
        let rows: Vec<Value> = serde_json::from_slice(&std::fs::read(data).unwrap()).unwrap();
        let mut s = Mind::parse(&serde_json::to_vec(&rows[0]).unwrap()).unwrap();
        for row in &rows[1..] {
            let now = row["t"].as_u64().unwrap();
            let cmd = row["cmd"].as_str().unwrap();
            if cmd == "idle" {
                s.idle(now, row["draw"].as_f64().unwrap())
            } else {
                s.apply(cmd, now, row["accepted"].as_bool().unwrap())
                    .unwrap();
            }
            assert_eq!(json!(s), row["state"], "at {now}");
            assert_eq!(s.view(now)["profile"], row["profile"], "at {now}");
        }
    }
}
