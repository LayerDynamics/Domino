mod compiler;
mod inventory;
mod lab;
mod media;
#[path = "../../mechanical/neck.rs"]
mod neck;
mod packages;
mod process;
use serde_json::{json, Value};
use std::{
    io::{self, Read, Write},
    net::{TcpListener, TcpStream},
    time::Duration,
};
fn board(action: &str) -> Option<Value> {
    if action == "inventory" {
        return inventory::read();
    }
    let remote = match action {
        "health" => "~/domino/domino-inspect health".to_string(),
        "lines" => "~/domino/domino-inspect lines".to_string(),
        "pulse" => "~/domino/domino-devices pulse".to_string(),
        "apps" => "~/domino/domino-app list".to_string(),
        "diagnostics" => {
            "cat /proc/uptime; df -k /home/arduino; ~/domino/domino-q --frame".to_string()
        }
        a if domino_sdk::COMMANDS.contains(&a) => format!("/home/arduino/domino/companionctl {a}"),
        _ => return None,
    };
    let out = process::run(
        crate::process::adb().ok()?.args(["shell", &remote]),
        vec![],
        34,
    )
    .ok()?;
    if matches!(action, "health" | "lines")
        && out.status.code() == Some(1)
        && out.stdout.starts_with(b"Arduino UnoQ")
    {
        return Some(json!({"report":String::from_utf8_lossy(&out.stdout)}));
    }
    if !out.status.success() {
        return None;
    }
    if matches!(
        action,
        "apps" | "diagnostics" | "pulse" | "lines" | "health"
    ) {
        return Some(json!({"report":String::from_utf8_lossy(&out.stdout)}));
    }
    let s: Value = serde_json::from_slice(&out.stdout).ok()?;
    (s["version"] == 1).then_some(s)
}
fn decoder_report(v: &Value) -> Value {
    let command = match v["name"].as_str() {
        Some("") => "~/domino/domino-driver list".to_owned(),
        Some(n)
            if n.len() <= 64
                && n.bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_') =>
        {
            format!("~/domino/domino-driver read {n}")
        }
        _ => return json!({"error":"Invalid decoder name"}),
    };
    let Ok(mut adb) = process::adb() else {
        return json!({"error":"Set ANDROID_SERIAL to the UNO Q serial"});
    };
    match process::run(adb.args(["shell", &command]), vec![], 6) {
        Ok(o) if o.status.success() => json!({"result":String::from_utf8_lossy(&o.stdout).trim()}),
        _ => {
            json!({"error":"Read failed. Check UNO Q connection, decoder binding and enabled state."})
        }
    }
}
fn head_path(v: &Value) -> Value {
    extern "C" {
        fn domino_path(input: *const f64, frames: *mut f64, capacity: i32) -> i32;
    }
    let Ok(input) = serde_json::from_value::<[f64; 8]>(v["path"].clone()) else {
        return json!({"error":"Enter all eight pose values"});
    };
    let mut frames = [[0f64; 4]; 256];
    // The FFI reads eight coordinates and writes at most 256 four-axis samples.
    let n = unsafe {
        domino_path(
            input.as_ptr(),
            frames.as_mut_ptr().cast(),
            frames.len() as i32,
        )
    };
    match n {
        -1 => {
            json!({"error":"Invalid pose. Center all three angles before lowering. Check individual limits and combined tilt."})
        }
        0..=256 => json!({"result":&frames[..n as usize]}),
        _ => json!({"error":"Trajectory generation failed"}),
    }
}
fn handle(mut stream: TcpStream, host: &str, token: &str, page: &str) -> io::Result<()> {
    stream.set_read_timeout(Some(Duration::from_secs(3)))?;
    stream.set_write_timeout(Some(Duration::from_secs(3)))?;
    let mut buf = [0; 8192];
    let mut n = 0;
    while !buf[..n].windows(4).any(|s| s == b"\r\n\r\n") {
        let k = stream.read(&mut buf[n..])?;
        if k == 0 {
            return Ok(());
        }
        n += k;
    }
    let request = String::from_utf8_lossy(&buf[..n]);
    let mut lines = request.lines();
    let first = lines
        .next()
        .unwrap_or("")
        .split_whitespace()
        .collect::<Vec<_>>();
    let headers: Vec<_> = lines
        .take_while(|s| !s.is_empty())
        .filter_map(|s| s.split_once(':'))
        .collect();
    let header = |key: &str, value: &str| {
        headers
            .iter()
            .filter(|(k, _)| k.eq_ignore_ascii_case(key))
            .map(|(_, v)| v.trim())
            .eq([value])
    };
    let (status, mime, body) = match first.as_slice() {
        ["GET", "/", "HTTP/1.1"] if header("host", host) => {
            ("200 OK", "text/html; charset=utf-8", page.to_string())
        }
        ["POST", path, "HTTP/1.1"]
            if header("host", host) && header("x-domino", token) && path.starts_with('/') =>
        {
            let cmd = &path[1..];
            if cmd == "lab" {
                let size = headers
                    .iter()
                    .find(|(k, _)| k.eq_ignore_ascii_case("content-length"))
                    .and_then(|(_, v)| v.trim().parse::<usize>().ok())
                    .unwrap_or(0);
                if size > 4194304 {
                    return Ok(());
                }
                let start = buf[..n].windows(4).position(|b| b == b"\r\n\r\n").unwrap() + 4;
                let mut payload = buf[start..n.min(start + size)].to_vec();
                let offset = payload.len();
                payload.resize(size, 0);
                stream.read_exact(&mut payload[offset..])?;
                let v = serde_json::from_slice(&payload).unwrap_or(Value::Null);
                let result = if v["op"] == "native-decoder" {
                    decoder_report(&v)
                } else if v["op"] == "head-path" {
                    head_path(&v)
                } else {
                    media::dispatch(v)
                };
                ("200 OK", "application/json", result.to_string())
            } else if domino_sdk::COMMANDS.contains(&cmd)
                || matches!(
                    cmd,
                    "inventory" | "apps" | "diagnostics" | "pulse" | "lines" | "health"
                )
            {
                (
                    "200 OK",
                    "application/json",
                    board(cmd)
                        .unwrap_or(json!({"accepted":false,"offline":true}))
                        .to_string(),
                )
            } else {
                ("403 Forbidden", "text/plain", String::new())
            }
        }
        _ => ("403 Forbidden", "text/plain", String::new()),
    };
    write!(stream,"HTTP/1.1 {status}\r\nContent-Type: {mime}\r\nContent-Length: {}\r\nCache-Control: no-store\r\nX-Frame-Options: DENY\r\nConnection: close\r\n\r\n{body}",body.len())
}
fn main() -> io::Result<()> {
    let host = "127.0.0.1:63064";
    let listener = TcpListener::bind(host)?;
    let mut bytes = [0; 24];
    std::fs::File::open("/dev/urandom")?.read_exact(&mut bytes)?;
    let token = bytes.iter().map(|b| format!("{b:02x}")).collect::<String>();
    let page = include_str!("../frontend/face.html")
        .replace("/*NAVIGATION*/", include_str!("../frontend/navigation.js"))
        .replace("/*MEDIA*/", include_str!("../frontend/media.js"))
        .replace("/*WORKBENCH*/", include_str!("../frontend/workbench.js"))
        .replace(
            "VIRTUAL CONTROL",
            if lab::on_board() {
                "UNO Q · VIRTUAL CONTROL"
            } else {
                "LOCAL · VIRTUAL CONTROL"
            },
        )
        .replace(
            "NOTE_TARGET",
            if lab::on_board() {
                "UNO Q"
            } else {
                "this computer"
            },
        )
        .replace("ACTION_TOKEN", &token);
    println!("http://{host}/");
    let page = std::sync::Arc::new(page);
    let token = std::sync::Arc::new(token);
    for stream in listener.incoming().flatten() {
        if std::sync::Arc::strong_count(&page) > 16 {
            continue;
        }
        let (page, token) = (page.clone(), token.clone());
        std::thread::spawn(move || {
            let _ = handle(stream, host, &token, &page);
        });
    }
    Ok(())
}
#[test]
fn reject() {
    assert!(board("greet extra").is_none())
}
