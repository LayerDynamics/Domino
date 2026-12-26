use serde_json::Value;
use std::{io::Write, os::unix::net::UnixStream, time::Duration};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
#[path = "../../platform/communication/router.rs"]
mod router;
use router::*;
#[path = "../../companion/personality/mind.rs"]
mod mind;
use mind::Mind;
use serde_json::json;
use std::{
    fs::{self, File},
    io::{ErrorKind, Read},
    os::unix::net::UnixListener,
    path::Path,
    thread,
    time::{Instant, SystemTime, UNIX_EPOCH},
};
const SOCK: &str = "/tmp/domino.sock";
const MEMORY: &str = "/state/memory.json";
#[path = "../../platform/runtime/clock.rs"]
mod clock;
use clock::*;
#[path = "../../companion/memory/store.rs"]
mod store;
use store::*;
#[path = "../../system/device-manager/bridge.rs"]
mod bridge;
use bridge::*;
#[path = "../../platform/hardware-abstraction/matrix.rs"]
mod matrix;
use matrix::*;
#[path = "../../platform/services/companion.rs"]
mod service;
use service::*;
fn main() -> Result<()> {
    let cmd = std::env::args().nth(1).unwrap_or_else(|| "status".into());
    match cmd.as_str() {
        "serve" => return serve(),
        "--frame" => {
            println!("Last matrix mode {}", rpc("domino_face", 0)?);
            return Ok(());
        }
        "--ready" => {
            ready()?;
            println!("STM32 ready");
            return Ok(());
        }
        "--check" => {
            let s = Mind::parse(&fs::read(MEMORY)?)?;
            println!("{}", json!(s));
            return Ok(());
        }
        "greet" => ready()?,
        _ => (),
    }
    let mut client = UnixStream::connect(SOCK)?;
    client.set_read_timeout(Some(Duration::from_secs(10)))?;
    client.write_all(cmd.as_bytes())?;
    client.shutdown(std::net::Shutdown::Write)?;
    let reply: Value = serde_json::from_reader(client)?;
    println!("{reply}");
    Ok(())
}
