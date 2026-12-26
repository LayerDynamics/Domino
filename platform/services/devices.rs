mod attention;
mod grants;
#[path = "../runtime/lab/mod.rs"]
mod runtime;
#[path = "../../firmware/boards/uno-q/user_led.rs"]
mod user_led;
use runtime::{clock, Lab};
use serde_json::{json, Value};
use std::{
    fs,
    path::PathBuf,
    sync::{Mutex, OnceLock},
};
struct Runtime {
    failure: Option<String>,
    state: Lab,
    path: PathBuf,
}
static SERVER: OnceLock<Mutex<Runtime>> = OnceLock::new();
impl Runtime {
    fn commit(&mut self, mut candidate: Lab) -> Result<(), String> {
        if self.failure.is_some() {
            return Err("Storage fault".into());
        }
        candidate.protect_supply();
        if let Err(e) = self.save(&candidate) {
            self.failure = Some(e.clone());
            self.state.safe_stop();
            return Err(e);
        }
        self.state = candidate;
        Ok(())
    }
    fn save(&self, state: &Lab) -> Result<(), String> {
        let tmp = self.path.with_extension("tmp");
        fs::File::create(&tmp)
            .and_then(|mut file| {
                serde_json::to_writer(&mut file, state)?;
                file.sync_all()
            })
            .and_then(|_| fs::rename(tmp, &self.path))
            .and_then(|_| fs::File::open(self.path.parent().unwrap())?.sync_all())
            .map_err(|e| e.to_string())
    }
}
pub fn start() -> std::io::Result<()> {
    use std::os::unix::fs::DirBuilderExt;
    let dir = local::directory();
    fs::DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(&dir)?;
    let lock = fs::File::create(dir.join("owner.lock"))?;
    lock.try_lock()?;
    let path = dir.join("lab.json");
    let mut state: Lab = if path.exists() {
        let mut raw: Value = serde_json::from_slice(&fs::read(&path)?)?;
        if raw.get("next_note").is_none() {
            let mut id = 0;
            if let Some(notes) = raw["notes"].as_array_mut() {
                for note in notes {
                    id += 1;
                    *note = json!({"id":id,"text":note.clone()});
                }
            }
            raw["next_note"] = json!(id);
        }
        serde_json::from_value(raw)?
    } else {
        Lab::new()
    };
    if std::env::args().nth(1).as_deref() == Some("check") {
        println!("State loaded, limits {}", state.view()["limits"]);
        return Ok(());
    }
    state.safe_stop();
    state.boot_pair();
    let runtime = Runtime {
        state,
        path,
        failure: None,
    };
    runtime
        .save(&runtime.state)
        .map_err(std::io::Error::other)?;
    assert!(SERVER.set(Mutex::new(runtime)).is_ok());
    std::thread::spawn(move || {
        let _guard = lock;
        let start = std::time::Instant::now();
        let baseline = clock();
        loop {
            std::thread::sleep(std::time::Duration::from_millis(25));
            let mut server = SERVER.get().unwrap().lock().unwrap();
            if server.failure.is_some() {
                continue;
            }
            if server
                .state
                .tick(baseline + start.elapsed().as_millis() as u64)
            {
                if let Err(e) = server.save(&server.state) {
                    server.failure = Some(e);
                    server.state.safe_stop()
                }
            }
        }
    });
    Ok(())
}
pub fn request(v: Value) -> Value {
    if v["op"] == "attend" {
        return attention::signal();
    }
    let mut server = SERVER.get().unwrap().lock().unwrap();
    if let Some(ref e) = server.failure {
        return json!({"error":format!("Persistence failure: {e}. Restore writable storage and restart.")});
    }
    let mut candidate = server.state.clone();
    let result = candidate.apply(&v);
    match result {
        Ok(data) => {
            if v["op"] != "read" {
                if let Err(e) = server.commit(candidate) {
                    return json!({"error":e});
                }
            }
            json!({"result":data,"state":server.state.view()})
        }
        Err(e) => json!({"error":e}),
    }
}
#[path = "../communication/local.rs"]
mod local;
fn main() -> std::io::Result<()> {
    use std::{io::Read, os::unix::net::UnixListener, time::Duration};
    if std::env::args().nth(1).as_deref() == Some("pulse") {
        return user_led::pulse();
    }
    if std::env::args().nth(1).as_deref() == Some("client") {
        let v: Value = serde_json::from_reader(std::io::stdin().take(4194305))?;
        println!("{}", local::call(&v)?);
        return Ok(());
    }
    start()?;
    if std::env::args().nth(1).as_deref() == Some("check") {
        return Ok(());
    }
    grants::listen()?;
    let path = local::directory().join("devices.sock");
    if path.exists() {
        fs::remove_file(&path)?
    }
    let listener = UnixListener::bind(path)?;
    println!("Virtual devices ready");
    for mut conn in listener.incoming().flatten() {
        let _ = conn.set_read_timeout(Some(Duration::from_secs(2)));
        let _ = conn.set_write_timeout(Some(Duration::from_secs(2)));
        if let Ok(v) = serde_json::from_reader((&mut conn).take(4194305)) {
            let _ = serde_json::to_writer(&mut conn, &request(v));
        }
    }
    Ok(())
}
