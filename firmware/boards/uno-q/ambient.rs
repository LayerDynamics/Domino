//! Request a fresh STM32 sample. No device configuration or bus scan.
use serde_json::Value;
use std::{io::Write, os::unix::net::UnixStream, time::Duration};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
#[allow(dead_code)]
#[path = "../../../platform/communication/router.rs"]
mod router;

fn main() -> Result<()> {
    match router::rpc_word("domino_ambient", 0)? {
        n @ 0..=65534 => println!("{n}"),
        _ => return Err("No fresh ambient reading".into()),
    }
    Ok(())
}
