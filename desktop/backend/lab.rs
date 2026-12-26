#[path = "../../platform/communication/local.rs"]
pub mod local;
use serde_json::{json, Value};
pub fn on_board() -> bool {
    std::env::var("DOMINO_TARGET").as_deref() == Ok("uno-q")
}
fn remote(v: &Value) -> std::io::Result<Value> {
    let out = super::process::run(
        crate::process::adb()?.args(["shell", "-T", "~/domino/domino-devices client"]),
        serde_json::to_vec(v)?,
        5,
    )?;
    if !out.status.success() {
        return Err(std::io::Error::other("UNO Q device service offline"));
    }
    Ok(serde_json::from_slice(&out.stdout)?)
}
pub fn request(v: Value) -> Value {
    let r = if on_board() {
        remote(&v)
    } else {
        local::call(&v)
    };
    r.unwrap_or_else(|e| json!({"error":format!("Device service unavailable: {e}")}))
}
