#[path = "../../system/init/listener.rs"]
mod init;
use super::*;
pub(super) fn serve() -> Result<()> {
    let path = Path::new(MEMORY);
    let (_lock, mut s, listener) = init::initialize(path)?;
    let mut face = render(&s);
    let mut signal = "unchecked";
    let mut retry = Instant::now() + Duration::from_secs(3);
    let mut due = Instant::now() + Duration::from_secs(15);
    loop {
        if Instant::now() >= due {
            s.autonomous_step(now(), (random()? >> 11) as f64 / 9007199254740992.);
            save(path, &s)?;
            face = render(&s);
            due = Instant::now() + Duration::from_secs(45 + random()? % 46);
        }
        if face.is_none() && Instant::now() >= retry {
            face = render(&s);
            retry = Instant::now() + Duration::from_secs(3);
        }
        let mut client = match listener.accept() {
            Ok((c, _)) => c,
            Err(e) if e.kind() == ErrorKind::WouldBlock => {
                thread::sleep(Duration::from_millis(80));
                continue;
            }
            Err(e) => return Err(e.into()),
        };
        client.set_read_timeout(Some(Duration::from_secs(2)))?;
        client.set_write_timeout(Some(Duration::from_secs(2)))?;
        let mut cmd = String::new();
        if (&client).take(64).read_to_string(&mut cmd).is_err() {
            continue;
        }
        let cmd = cmd.trim();
        let accepted = cmd == "greet" && matches!(rpc("domino_attend", 1), Ok(1));
        if cmd == "greet" {
            signal = if accepted {
                "acknowledged"
            } else {
                "unconfirmed"
            }
        }
        let t = now();
        let Ok(result) = s.apply(cmd, t, accepted) else {
            continue;
        };
        if cmd != "status"
            && (cmd != "greet" || accepted)
            && !matches!(result, Some("limit" | "cooldown" | "familiar" | "stale"))
        {
            save(path, &s)?;
            face = render(&s)
        }
        let mut v = s.view(t);
        for (key, val) in [
            ("core", json!("domino-native-0.7")),
            ("tilt", json!("not_configured")),
            ("signal", json!(signal)),
            ("result", json!(result)),
            ("face", json!(face)),
            ("accepted", json!(accepted)),
        ] {
            v[key] = val;
        }
        let _ = serde_json::to_writer(&mut client, &v);
    }
}
