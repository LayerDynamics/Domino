// Read-only access to the companion profile. Only signal attention on explicit
// interaction. Never modify persistent preferences or the idle face.
use serde_json::{json, Value};
use std::{io::Write, os::unix::net::UnixStream, time::Duration};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
#[path = "../communication/router.rs"]
mod router;
pub fn signal() -> Value {
    let response = (|| -> Result<Value> {
        let state: Value = serde_json::from_slice(&std::fs::read("/identity/memory.json")?)?;
        if state["quiet"] != false {
            return Ok(json!({"result":"quiet"}));
        }
        if router::rpc("domino_attend", 1)? != 1 {
            return Err("Unconfirmed".into());
        }
        std::thread::sleep(Duration::from_millis(80));
        Ok(json!({"result":"acknowledged","frame":router::rpc("domino_face",0)?}))
    })();
    response.unwrap_or_else(|_| json!({"result":"no matrix confirmation"}))
}
