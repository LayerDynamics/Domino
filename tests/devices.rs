// Exercise the shipped IPC service. No physical devices or user state.
use serde_json::{json, Value};
use std::{
    fs,
    path::PathBuf,
    process::{Child, Command},
    thread,
    time::Duration,
};
#[path = "../platform/communication/local.rs"]
mod local;
struct Service(Child, PathBuf);
impl Service {
    fn start(dir: PathBuf) -> Self {
        let mut s = Self(
            Command::new(env!("CARGO_BIN_EXE_domino-devices"))
                .env("DOMINO_LAB", &dir)
                .spawn()
                .unwrap(),
            dir,
        );
        for _ in 0..100 {
            assert!(s.0.try_wait().unwrap().is_none());
            if local::call(&json!({"op":"read"})).is_ok() {
                return s;
            }
            thread::sleep(Duration::from_millis(20));
        }
        panic!("device service did not become ready")
    }
}
impl Drop for Service {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}
fn ok(v: Value) -> Value {
    let a = local::call(&v).unwrap();
    assert!(a["error"].is_null(), "{a}");
    a
}
fn rejected(v: Value) {
    let a = local::call(&v).unwrap();
    assert!(a["error"].is_string(), "{a}")
}
fn state() -> Value {
    ok(json!({"op":"read"}))["state"].take()
}
#[test]
fn actual_runtime() {
    let dir = std::env::temp_dir().join(format!("q{}", std::process::id()));
    fs::create_dir(&dir).unwrap();
    std::env::set_current_dir(dir.parent().unwrap()).unwrap();
    let dir = PathBuf::from(dir.file_name().unwrap());
    std::env::set_var("DOMINO_LAB", &dir);
    let request = |id: &str| json!({"op":"gaze","version":1,"id":id,"source":"desktop","intent":"attend","target":"seated_user","quiet":true});
    let eyes = |id: &str| json!({"op":"gaze","action":"eyes","id":id,"enabled":true});
    let pre = Service::start(dir.clone());
    ok(request("abandoned"));
    drop(pre);
    let service = Service::start(dir);
    // lui x1,1 / addi x2,zero,1 / sw x2,8(x1) / j .
    let rom: Vec<u8> = [0x10b7u32, 0x100113, 0x20a423, 0x6f]
        .into_iter()
        .flat_map(u32::to_le_bytes)
        .collect();
    for target in 0..2 {
        ok(json!({"op":"cpu","action":"flash","target":target,"bytes":rom}));
    }
    for action in ["off", "load"] {
        thread::sleep(Duration::from_millis(80));
        let before = state()["pair"].clone();
        ok(json!({"op":"power","action":action,"load_ma":1300}));
        let after = state()["pair"].clone();
        for i in 0..2 {
            assert_eq!(before[i]["gpio"], 1);
            assert_eq!(after[i]["gpio"], 0);
            assert_eq!(after[i]["boot"], before[i]["boot"]);
            assert_eq!(after[i]["ms"], 0);
        }
        ok(json!({"op":"power","action":"load","load_ma":0}));
        ok(json!({"op":"power","action":"reset"}));
        ok(json!({"op":"power","action":"on"}));
        for i in 0..2 {
            assert_eq!(
                state()["pair"][i]["boot"],
                before[i]["boot"].as_u64().unwrap() + 1
            );
        }
    }
    rejected(eyes("abandoned"));
    assert_eq!(ok(request("abandoned"))["result"], "duplicate");
    assert_eq!(state()["gaze"]["phase"], "expired");
    ok(request("power"));
    ok(json!({"op":"power","action":"off"}));
    ok(json!({"op":"power","action":"on"}));
    rejected(eyes("power"));
    ok(request("interrupt"));
    ok(eyes("interrupt"));
    rejected(eyes("interrupt"));
    rejected(json!({"op":"servo","action":"move","angle":125,"speed":30}));
    ok(json!({"op":"servo","action":"stop"}));
    thread::sleep(Duration::from_millis(210));
    assert_eq!(state()["gaze"]["phase"], "interrupted");
    assert_eq!(state()["angle"], 90.);
    ok(json!({"op":"servo","action":"reset"}));
    println!("No stale gaze after restart, power loss or manual stop");
    ok(json!({"op":"timer","name":"axis","ms":200,"action":"save","source":"servo 150"}));
    thread::sleep(Duration::from_millis(390));
    let angle = state()["angle"].as_f64().unwrap();
    assert!(angle > 90. && angle < 150.);
    ok(json!({"op":"servo","action":"stop"}));
    let frozen = state()["angle"].clone();
    thread::sleep(Duration::from_millis(510));
    assert_eq!(state()["angle"], frozen);
    rejected(json!({"op":"script","source":"servo 90"}));
    ok(json!({"op":"servo","action":"reset"}));
    ok(json!({"op":"sequence","action":"save","name":"path","ms":50,"points":"135,90"}));
    ok(json!({"op":"sequence","action":"replay","name":"path"}));
    thread::sleep(Duration::from_millis(270));
    assert!(state()["motion"].is_object());
    ok(json!({"op":"timer","name":"other","action":"save","ms":200,"source":"toggle 11"}));
    let before = state()["jobs"]["timer/other"]["runs"].as_u64().unwrap();
    rejected(json!({"op":"timer","name":"second","action":"save","ms":200,"source":"toggle 11"}));
    rejected(json!({"op":"script","source":"pin 8 1; servo 999"}));
    assert_eq!(state()["pins"][8]["value"], 0);
    let until = state()["now"].as_u64().unwrap() + 1200;
    ok(json!({"op":"schedule","action":"save","name":"once","at":until,"source":"pin 9 1"}));
    let d = service.1.clone();
    drop(service);
    let _next = Service::start(d);
    assert!(!state()["axis"]["enabled"].as_bool().unwrap());
    assert!(state()["motion"].is_null());
    thread::sleep(Duration::from_millis(1450));
    let s = state();
    assert_eq!(s["pins"][9]["value"], 1);
    assert_eq!(s["jobs"]["schedule/once"]["runs"], 1);
    assert!(s["jobs"]["timer/other"]["runs"].as_u64().unwrap() > before);
    rejected(json!({"op":"schedule","name":"once","action":"start"}));
    assert_eq!(s["jobs"]["timer/axis"]["running"], false);
    println!(
        "Restarted runtime: servo held at {}, timer runs {}, one-shot runs {}",
        s["angle"], s["jobs"]["timer/other"]["runs"], s["jobs"]["schedule/once"]["runs"]
    );

    let lease = |pin, action| json!({"op":"lease","id":"432","owner":"domino-app-test","pin":pin,"action":action});
    rejected(lease(11, "reserve"));
    ok(lease(10, "reserve"));
    rejected(json!({"op":"digital","action":"output","pin":10,"value":1}));
    rejected(json!({"op":"timer","action":"save","name":"other2","source":"toggle 10","ms":300}));
    let dir = _next.1.clone();
    let grant = |byte| {
        use std::io::{Read, Write};
        let mut sock = std::os::unix::net::UnixStream::connect(dir.join("pin10/io")).unwrap();
        sock.write_all(&[byte]).unwrap();
        let mut b = [0];
        sock.read_exact(&mut b).unwrap();
        b[0]
    };
    assert_eq!(grant(b'1'), b'1');
    ok(json!({"op":"timer","name":"other","action":"stop"}));
    fs::create_dir(dir.join("lab.tmp")).unwrap();
    assert_eq!(grant(b'0'), b'!');
    fs::remove_dir(dir.join("lab.tmp")).unwrap();
    assert_eq!(grant(b'0'), b'!');
    rejected(json!({"op":"script","source":"toggle 4"}));
    drop(_next);
    let _restart = Service::start(dir.clone());
    assert_eq!(grant(b'?'), b'1');
    ok(lease(10, "release"));
    assert_eq!(grant(b'1'), b'!');
    ok(json!({"op":"script","source":"pin 10 0"}));
    println!("Both lease conflicts rejected. Storage fault froze IPC, restart recovered high, release revoked access.");
}
