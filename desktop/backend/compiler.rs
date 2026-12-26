// Compile owner-provided source locally. The produced binary only runs in the
// UNO Q package sandbox. No caller-provided compiler or shell arguments.
use std::{fs, io, os::unix::fs::DirBuilderExt, path::PathBuf, process::Command};
struct Scratch(PathBuf);
impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
pub fn build(source: &str, lang: &str) -> Result<Vec<u8>, String> {
    if source.trim().is_empty() || source.len() > 32768 {
        return Err("Enter up to 32 KiB of source".into());
    }
    let result = (|| -> io::Result<Result<Vec<u8>, String>> {
        let root = super::lab::local::directory().join("compiler");
        fs::DirBuilder::new()
            .recursive(true)
            .mode(0o700)
            .create(&root)?;
        let tmp = root.join(format!(
            "{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap_or_default()
                .as_nanos()
        ));
        fs::DirBuilder::new().mode(0o700).create(&tmp)?;
        let dir = Scratch(tmp.canonicalize()?);
        let file = match lang {
            "rust" => "app.rs",
            "c" => "app.c",
            "cpp" => "app.cpp",
            _ => return Ok(Err("Select Rust, C or C++".into())),
        };
        fs::write(dir.0.join(file), source)?;
        fs::write(
            dir.0.join("domino_pin.h"),
            include_bytes!("../../sdk/c/pin.h"),
        )?;
        let cpp = lang == "cpp";
        let mut cmd = if lang == "rust" {
            let mut rust = Command::new("rustc");
            rust.current_dir(&dir.0).args([
                "--edition=2021",
                "--target=aarch64-unknown-linux-musl",
                "-Clinker=rust-lld",
                "-Ctarget-feature=+crt-static",
                "-Copt-level=s",
                "-Cpanic=abort",
                "-Cstrip=symbols",
                file,
                "-o",
                "app",
            ]);
            rust
        } else {
            let mut cmd = Command::new("zig");
            cmd.current_dir(&dir.0).arg(if cpp { "c++" } else { "cc" });
            if cpp {
                cmd.arg("-nostdlib++");
            }
            let root = root.canonicalize()?;
            cmd.env("ZIG_GLOBAL_CACHE_DIR", root.join("global"))
                .env("ZIG_LOCAL_CACHE_DIR", dir.0.join("cache"));
            cmd.args([
                "-target",
                "aarch64-linux-musl",
                "-static",
                "-Os",
                "-Wall",
                "-Wextra",
                file,
                "-o",
                "app",
            ]);
            cmd
        };
        let out = super::process::run(&mut cmd, vec![], 90)?;
        if !out.status.success() {
            return Ok(Err(String::from_utf8_lossy(&out.stderr)
                .chars()
                .take(2048)
                .collect()));
        }
        let bytes = fs::read(dir.0.join("app"))?;
        if bytes.len() > 1000000
            || bytes.len() < 64
            || !bytes.starts_with(b"\x7fELF\x02\x01")
            || bytes[18..20] != [183, 0]
        {
            return Ok(Err("Expected static ARM64 image under 1 MB".into()));
        }
        Ok(Ok(bytes))
    })();
    result.map_err(|e| format!("Local {lang} build: {e}"))?
}
