//! Native CLI checks, one disposable identity per test, no desktop or ADB.
use serde_json::Value;
use std::{
    fs,
    io::{BufRead, BufReader},
    os::unix::fs::PermissionsExt,
    path::PathBuf,
    process::{Command, Output, Stdio},
    sync::atomic::{AtomicUsize, Ordering},
};

struct Fixture(PathBuf);
impl Fixture {
    fn new() -> Self {
        static ID: AtomicUsize = AtomicUsize::new(0);
        let p = std::env::temp_dir().join(format!(
            "domino-standalone-{}-{}",
            std::process::id(),
            ID.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&p).unwrap();
        Self(p)
    }
    fn cmd(&self) -> Command {
        let mut c = Command::new(env!("CARGO_BIN_EXE_domino-standalone"));
        c.env("DOMINO_PROFILE", self.0.join("owner"))
            .env_remove("DOMINO_MODELS")
            .env("PATH", "")
            .stdin(Stdio::null());
        c
    }
    fn call(&self, args: &[&str]) -> Value {
        let Output {
            stdout,
            stderr,
            status,
        } = self.cmd().args(args).output().unwrap();
        assert!(
            status.success(),
            "{args:?} {}",
            String::from_utf8_lossy(&stderr)
        );
        serde_json::from_slice(&stdout).unwrap()
    }
    fn reject(&self, args: &[&str]) {
        let output = self.cmd().args(args).output().unwrap();
        assert!(!output.status.success(), "{args:?}");
        assert!(output.stdout.is_empty());
    }
    fn profile(&self) -> PathBuf {
        self.0.join("owner/profile.json")
    }
}
impl Drop for Fixture {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
#[test]
fn standalone_teach_recall_correct_delete_without_model() {
    let p = Fixture::new();
    assert_eq!(p.call(&["ask", "Tell a joke"])["provider"], "offline");
    p.call(&["remember", "My desk plant is named Clover"]);
    assert_eq!(
        p.call(&["ask", "What is my desk plant called?"])["answer"],
        "Clover"
    );
    assert_eq!(
        p.call(&["ask", "What is its name again?"])["answer"],
        "Clover"
    );
    p.reject(&["correct", "1", ""]);
    assert_eq!(
        p.call(&["notes"])[0]["text"],
        "My desk plant is named Clover"
    );
    p.call(&["correct", "1", "My desk plant is named Meadow"]);
    p.reject(&["forget", "1"]);
    assert_eq!(
        p.call(&["ask", "What is the name of my desk plant?"])["answer"],
        "Meadow"
    );
    p.call(&["forget", "2"]);
    assert_eq!(
        p.call(&["ask", "What is my desk plant called?"])["grounding"],
        "unknown"
    );
    let file = fs::read_to_string(p.profile()).unwrap();
    assert!(!file.contains("Meadow") && !file.contains("Clover"));
}
#[test]
fn standalone_archive_migrates_identity_and_refuses_damaged_input() {
    let a = Fixture::new();
    let b = Fixture::new();
    a.call(&["remember", "My desk plant is called Pepper"]);
    a.call(&["shape-88"]);
    a.call(&["greet"]);
    a.call(&["quiet"]);
    assert_eq!(a.call(&["more-playful"])["result"], "saved");
    assert_eq!(a.call(&["more-playful"])["result"], "cooldown");
    a.call(&["ask", "What's my desk plant called?"]);
    let file = a.0.join("identity.json");
    let path = file.to_str().unwrap();
    a.call(&["export", path]);
    assert_eq!(
        fs::metadata(path).unwrap().permissions().mode() & 0o777,
        0o600
    );
    a.reject(&["export", path]);
    let bad = a.0.join("damaged.json");
    let mut invalid: Value = serde_json::from_slice(&fs::read(path).unwrap()).unwrap();
    invalid["book"]["notes"][0]["uid"] = "invalid".into();
    fs::write(&bad, invalid.to_string()).unwrap();
    b.reject(&["import", bad.to_str().unwrap()]);
    assert!(!b.profile().exists());
    b.call(&["import", path]);
    b.reject(&["import", path]);
    assert_eq!(
        fs::read(a.profile()).unwrap(),
        fs::read(b.profile()).unwrap()
    );
    assert_eq!(b.call(&["status"])["expression"], 5);
    assert_eq!(
        b.call(&["ask", "What is its name again?"])["answer"],
        "Pepper"
    );
    assert_eq!(b.call(&["shape-88"])["result"], "familiar");
    assert_eq!(
        b.call(&["status"])["mind"]["profile"]["preferences"]["playful"],
        1
    );
    fs::write(b.profile(), b"{").unwrap();
    b.reject(&["greet"]);
    assert_eq!(fs::read(b.profile()).unwrap(), b"{");
}
#[test]
fn standalone_autonomy_survives_kill_and_concurrent_clients() {
    let p = Fixture::new();
    let mut child = p
        .cmd()
        .args(["run", "1"])
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut responses = BufReader::new(child.stdout.take().unwrap()).lines();
    assert!(responses.next().unwrap().unwrap().contains("ready"));
    let second = p.cmd().args(["run", "1"]).output().unwrap();
    assert!(!second.status.success());
    let clients = (0..8)
        .map(|i| {
            p.cmd()
                .args(["remember", &format!("note {i}")])
                .stdout(Stdio::null())
                .spawn()
                .unwrap()
        })
        .collect::<Vec<_>>();
    for mut client in clients {
        assert!(client.wait().unwrap().success())
    }
    let tick: Value = serde_json::from_str(&responses.next().unwrap().unwrap()).unwrap();
    assert_eq!(tick["idle_events"], 1);
    child.kill().unwrap();
    child.wait().unwrap();
    fs::write(p.0.join("owner/.domino-unfinished.pending"), b"{").unwrap();
    let status = p.call(&["status"]);
    assert_eq!(status["notes"], 8);
    assert!(status["mind"]["idle_events"].as_u64().unwrap() >= 1);
    assert_ne!(status["mind"]["energy"], 70);
    let mut restart = p
        .cmd()
        .args(["run", "1"])
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut more = BufReader::new(restart.stdout.take().unwrap()).lines();
    assert!(more.next().unwrap().unwrap().contains("ready"));
    let next: Value = serde_json::from_str(&more.next().unwrap().unwrap()).unwrap();
    restart.kill().unwrap();
    restart.wait().unwrap();
    assert!(next["idle_events"].as_u64().unwrap() >= 2);
    println!(
        "standalone notes={} idle_before={} idle_after={} duplicate_rejected={}",
        status["notes"],
        tick["idle_events"],
        next["idle_events"],
        !second.status.success()
    );
}
