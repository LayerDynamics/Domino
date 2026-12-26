// Offline attention session using the same shaft and feedback model as the device service.
use serde::{Deserialize, Serialize};
use std::{
    collections::HashSet,
    thread,
    time::{Duration, Instant},
};
#[path = "../platform/hardware-abstraction/axis.rs"]
mod axis;
use axis::Joint;
mod servo;
#[derive(Default)]
struct Session {
    axis: servo::Servo,
    seen: HashSet<String>,
}
impl Session {
    fn request(
        &mut self,
        id: &str,
        text: &str,
        connected: bool,
        mut emit: impl FnMut(&str, &str, i64),
        mut wait: impl FnMut(u64),
    ) {
        if !self.seen.insert(id.into()) {
            emit("I01", "duplicate", self.axis.feedback_ticks);
            return;
        }
        if !domino_sdk::attention(text) {
            emit("I01", "unsupported", self.axis.feedback_ticks);
            return;
        }
        emit("I01", "quiet chat", self.axis.feedback_ticks);
        emit("I02", "eyes up", self.axis.feedback_ticks);
        wait(150);
        if connected {
            let home = self.axis.feedback();
            for position in [home + 12., home] {
                self.axis.command(position);
                emit("I03", "command", self.axis.feedback_ticks);
                while (self.axis.feedback() - position).abs() > 0.05 {
                    wait(20);
                    self.axis.step(20);
                    if self.axis.fault {
                        emit("I04", "stalled", self.axis.feedback_ticks);
                        self.axis.inhibit();
                        break;
                    }
                    emit("I04", "feedback", self.axis.feedback_ticks);
                }
                if self.axis.fault {
                    break;
                }
                emit("I04", "settled", self.axis.feedback_ticks);
                if position != home {
                    wait(700)
                }
            }
        } else {
            emit("I04", "tilt unavailable", self.axis.feedback_ticks)
        }
        emit("I02", "eyes idle", self.axis.feedback_ticks)
    }
}
fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let input = args
        .iter()
        .find(|s| !s.starts_with("--"))
        .map(String::as_str)
        .unwrap_or("Domino, look at me");
    let id = format!("{}-1", std::process::id());
    let mut s = Session::default();
    s.axis.jammed = args.iter().any(|x| x == "--jam");
    let now = Instant::now();
    for _ in 0..=usize::from(args.iter().any(|x| x == "--retry")) {
        s.request(&id,input,!args.iter().any(|x|x=="--no-axis"),|interface,event,ticks|println!("{}",serde_json::json!({"mode":"SIM","elapsed_ms":now.elapsed().as_millis(),"interface":interface,"event":event,"request_id":id,"ticks":ticks})),|ms|thread::sleep(Duration::from_millis(ms)))
    }
}
#[test]
fn stall_then_duplicate() {
    let mut s = Session::default();
    s.axis.jammed = true;
    let mut trace = vec![];
    for _ in 0..2 {
        s.request(
            "q",
            "domino look at me",
            true,
            |_, event, _| trace.push(event.to_owned()),
            |_| {},
        )
    }
    assert!(trace.iter().any(|v| v == "stalled"));
    assert!(!trace.iter().any(|v| v == "settled"));
    assert_eq!(trace.last().unwrap(), "duplicate")
}
