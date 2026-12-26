//! Local project workspace. Applications always run via domino-app.
use std::{
    env,
    fs::{self, File, OpenOptions},
    io::{self, Read, Write},
    os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt},
    path::{Path, PathBuf},
    process::Command,
};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const MAX: u64 = 32768;

fn name(s: &str) -> Result<&str> {
    if s.is_empty() || s.len() > 20 || !s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') {
        return Err("Use 1–20 ASCII letters, digits or hyphens".into());
    }
    Ok(s)
}
fn project(s: &str) -> Result<(&str, &str)> {
    let (n, ext) = s.split_once('.').ok_or("Expected a project file")?;
    if !matches!(ext, "py" | "rs" | "c" | "cpp") {
        return Err("Expected .py, .rs, .c or .cpp".into());
    }
    Ok((name(n)?, ext))
}
fn text(source: impl Read) -> Result<String> {
    let mut s = String::new();
    source.take(MAX + 1).read_to_string(&mut s)?;
    if s.len() > MAX as usize || s.trim().is_empty() || s.contains('\0') {
        return Err("Expected 1–32768 bytes of UTF-8 source".into());
    }
    Ok(s)
}
fn save(path: &Path, data: &[u8]) -> Result<()> {
    let dir = path.parent().unwrap();
    let tmp = dir.join(format!(".write-{}", std::process::id()));
    let mut f = OpenOptions::new()
        .create_new(true)
        .write(true)
        .mode(0o600)
        .open(&tmp)?;
    let mut commit = || -> io::Result<()> {
        f.write_all(data)?;
        f.sync_all()?;
        fs::rename(&tmp, path)?;
        File::open(dir)?.sync_all()
    };
    if let Err(e) = commit() {
        let _ = fs::remove_file(tmp);
        return Err(e.into());
    }
    Ok(())
}
fn workspace() -> Result<PathBuf> {
    let root = match env::var_os("DOMINO_WORKSPACE") {
        Some(p) => PathBuf::from(p),
        None => PathBuf::from(env::var("HOME")?).join(".local/share/domino/workbench"),
    };
    fs::DirBuilder::new()
        .recursive(true)
        .mode(0o700)
        .create(&root)?;
    if fs::metadata(&root)?.permissions().mode() & 0o077 != 0 {
        return Err("Workspace must be private (0700)".into());
    }
    Ok(root.canonicalize()?)
}

const HELP: &str = "domino-workbench files | save FILE < source | show FILE | edit FILE LINE TEXT
  check FILE | install FILE | run FILE | update FILE
  list | start NAME | logs NAME | stop NAME | remove NAME
  companion [COMMAND ...]
Source files: NAME.py, NAME.c, NAME.cpp, NAME.rs. Only trusted source.
run installs and starts a new workbench-NAME app. Use update for an installed app.";
#[path = "../../desktop/backend/compiler.rs"]
mod compiler;
#[path = "../../desktop/backend/process.rs"]
mod process;

// Share the Studio compiler and its ARM64 target flags. Cache and temporary
// input live in the workbench directory instead of the desktop environment.
mod lab {
    pub mod local {
        pub fn directory() -> std::path::PathBuf {
            super::super::workspace().expect("Workspace no longer available")
        }
    }
}
fn manager(op: &str, app: Option<&str>, payload: Option<(&str, &Path)>) -> Result<()> {
    let mut cmd = Command::new(PathBuf::from(env::var("HOME")?).join("domino/domino-app"));
    cmd.arg(op);
    if let Some(n) = app {
        cmd.arg(format!("workbench-{}", name(n)?));
    }
    if let Some((runtime, path)) = payload {
        cmd.arg(runtime).arg(path);
    }
    let status = cmd
        .status()
        .map_err(|e| format!("Cannot invoke ~/domino/domino-app: {e}"))?;
    if !status.success() {
        return Err(format!("Manager {op} failed ({status})").into());
    }
    Ok(())
}
fn deploy(op: &str, n: &str, ext: &str, path: &Path, source: &str) -> Result<()> {
    let action = if op == "run" { "install" } else { op };
    if ext == "py" {
        if op == "check" {
            // Syntax only. Installation always uses the manager's image-specific check.
            let output = process::run(
                Command::new("python3").args([
                    "-I",
                    "-S",
                    "-B",
                    "-c",
                    "import sys; compile(sys.stdin.buffer.read(), 'project', 'exec')",
                ]),
                source.as_bytes().to_vec(),
                10,
            )?;
            if !output.status.success() {
                return Err(String::from_utf8_lossy(&output.stderr).to_string().into());
            }
            println!("Python syntax OK");
            return Ok(());
        }
        manager(action, Some(n), Some(("python", path)))?;
    } else {
        let bytes = compiler::build(source, if ext == "rs" { "rust" } else { ext })?;
        if op == "check" {
            println!("ARM64 ELF {} bytes", bytes.len());
            return Ok(());
        }
        let image = path.with_extension("elf");
        save(&image, &bytes)?;
        manager(action, Some(n), Some(("native", &image)))?;
    }
    if op == "run" {
        manager("start", Some(n), None)?;
    }
    Ok(())
}
fn main() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let op = args.first().map(String::as_str).unwrap_or("help");
    match (op, args.len()) {
        ("help" | "--help" | "-h", _) => {
            println!("{HELP}");
            return Ok(());
        }
        ("list", 1) => return manager("list", None, None),
        ("start" | "logs" | "stop" | "remove", 2) => return manager(op, Some(&args[1]), None),
        ("companion", _) => {
            let bin = env::current_exe()?.with_file_name("domino-standalone");
            let mut cmd = Command::new(bin);
            if env::var_os("DOMINO_PROFILE").is_none() {
                cmd.env(
                    "DOMINO_PROFILE",
                    PathBuf::from(env::var("HOME")?).join(".local/state/domino-standalone"),
                );
            }
            // Preserve stdin and signal handling for interactive use and the scheduler.
            use std::os::unix::process::CommandExt;
            return Err(cmd.args(&args[1..]).exec().into());
        }
        ("files", 1) => {
            let mut files = Vec::new();
            for entry in fs::read_dir(workspace()?)? {
                let entry = entry?;
                let file = entry.file_name();
                if entry.file_type()?.is_file() && project(&file.to_string_lossy()).is_ok() {
                    files.push(file);
                }
            }
            files.sort();
            for file in files {
                println!("{}", file.to_string_lossy());
            }
            return Ok(());
        }
        ("save" | "show" | "check" | "install" | "run" | "update", 2) | ("edit", 4) => (),
        _ => return Err(HELP.into()),
    }
    let (n, ext) = project(&args[1])?;
    let root = workspace()?;
    let path = root.join(&args[1]);
    let new = if op == "save" {
        Some(text(io::stdin())?)
    } else {
        None
    };
    let lock = File::open(&root)?;
    lock.lock()?;
    if path.is_symlink() || (path.try_exists()? && !path.is_file()) {
        return Err("Expected a regular project file".into());
    }
    if let Some(data) = new {
        save(&path, data.as_bytes())?;
        println!("Saved {} bytes to {}", data.len(), args[1]);
        return Ok(());
    }
    let source = text(File::open(&path)?)?;
    match op {
        "show" => print!("{source}"),
        "edit" => {
            let line = args[2]
                .parse::<usize>()?
                .checked_sub(1)
                .ok_or("Lines start at 1")?;
            let mut lines: Vec<_> = source.lines().collect();
            let replacement = args[3].as_str();
            if replacement.contains(['\r', '\n']) {
                return Err("Use save for multiple lines".into());
            }
            *lines.get_mut(line).ok_or("Line out of range")? = replacement;
            let edited = lines.join("\n") + if source.ends_with('\n') { "\n" } else { "" };
            save(&path, text(edited.as_bytes())?.as_bytes())?;
            println!("Updated {} line {}", args[1], line + 1);
        }
        _ => deploy(op, n, ext, &path, &source)?,
    }
    Ok(())
}
