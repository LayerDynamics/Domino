// Drain both pipes while waiting so output volume cannot hold up the stop control.
use std::{
    io::{self, Write},
    process::{Command, Output, Stdio},
    thread,
    time::{Duration, Instant},
};
/// Always select an explicit device, even when only one is connected.
pub fn adb() -> io::Result<Command> {
    adb_for(&std::env::var("ANDROID_SERIAL").unwrap_or_default())
}

fn adb_for(serial: &str) -> io::Result<Command> {
    if serial.trim().is_empty() {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "Set ANDROID_SERIAL to the UNO Q serial",
        ));
    }
    let mut cmd = Command::new("adb");
    cmd.args(["-s", serial.trim()]);
    Ok(cmd)
}

pub fn run(cmd: &mut Command, input: Vec<u8>, seconds: u64) -> io::Result<Output> {
    let mut child = cmd
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    let mut stdin = child.stdin.take().unwrap();
    let stdout = child.stdout.take().unwrap();
    let stderr = child.stderr.take().unwrap();
    let writer = thread::spawn(move || stdin.write_all(&input));
    let drain = |mut pipe: Box<dyn std::io::Read + Send>| {
        thread::spawn(move || {
            let mut buffer = [0u8; 8192];
            let mut data = vec![];
            loop {
                let n = pipe.read(&mut buffer)?;
                if n == 0 {
                    break;
                }
                if data.len() < 4194304 {
                    data.extend(&buffer[..n])
                }
            }
            Ok::<_, io::Error>(data)
        })
    };
    let out = drain(Box::new(stdout));
    let err = drain(Box::new(stderr));
    let start = Instant::now();
    let status = loop {
        if let Some(s) = child.try_wait()? {
            break s;
        }
        if start.elapsed() > Duration::from_secs(seconds) {
            let _ = child.kill();
            let _ = child.wait();
            return Err(io::Error::new(
                io::ErrorKind::TimedOut,
                "Local process timed out",
            ));
        }
        thread::sleep(Duration::from_millis(15));
    };
    if status.success() {
        writer
            .join()
            .map_err(|_| io::Error::other("Input closed"))??;
    }
    Ok(Output {
        status,
        stdout: out
            .join()
            .map_err(|_| io::Error::other("Output closed"))??,
        stderr: err
            .join()
            .map_err(|_| io::Error::other("Diagnostics closed"))??,
    })
}

#[cfg(test)]
mod tests {
    use super::adb_for;

    #[test]
    fn adb_requires_an_explicit_device() {
        assert!(adb_for("").is_err());
        assert!(adb_for("  ").is_err());
        let cmd = adb_for("test-uno").unwrap();
        assert_eq!(cmd.get_args().collect::<Vec<_>>(), ["-s", "test-uno"]);
    }
}
