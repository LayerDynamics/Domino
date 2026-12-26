use super::*;
#[path = "../../platform/communication/local.rs"]
mod local;
fn lease(action: &str, name: &str, id: u128, pin: usize) -> Result<()> {
    let owner = name.split('.').next().unwrap();
    let r = local::call(
        &serde_json::json!({"op":"lease","action":action,"id":id.to_string(),"owner":owner,"pin":pin}),
    )?;
    if r["result"] != true {
        return Err(r["error"]
            .as_str()
            .unwrap_or("No lease support")
            .to_owned()
            .into());
    }
    Ok(())
}
pub(super) fn create(name: &str, runtime: &str, source: &str) -> Result<()> {
    let pin = env::var("DOMINO_PIN")
        .ok()
        .map(|s| s.parse::<usize>())
        .transpose()?;
    if let Some(n) = pin {
        if n >= 16 {
            return Err("Unknown virtual pin".into());
        }
        let peers = docker(&[
            "ps",
            "-a",
            "--filter",
            &format!("label=domino.pin={n}"),
            "--format",
            "{{.Names}}",
        ])?;
        if peers
            .lines()
            .any(|owner| Some(owner) != name.strip_suffix(".next"))
        {
            return Err("Another package owns this pin".into());
        }
    }
    let path = Path::new(source).canonicalize()?;
    if !path.is_file() {
        return Err("expected a single executable or script".into());
    }
    let (image, entry) = match runtime {
        "python" => (PYTHON.to_owned(), "python"),
        "native" => {
            let bytes = fs::read(&path)?;
            if bytes.len() < 64 || &bytes[..6] != b"\x7fELF\x02\x01" || bytes[18..20] != [183, 0] {
                return Err("expected ARM64 ELF".into());
            }
            (
                inspect("domino-companion", "{{.Image}}")?,
                "/domino-user-app",
            )
        }
        _ => return Err("supported targets: python, native".into()),
    };
    use std::os::unix::fs::PermissionsExt;
    let dir = Path::new(&env::var("HOME")?).join(".local/share/domino/apps");
    fs::create_dir_all(&dir)?;
    let id = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_nanos();
    let stored = dir.join(id.to_string());
    fs::copy(&path, &stored)?;
    fs::set_permissions(&stored, fs::Permissions::from_mode(0o555))?;
    if runtime == "python" {
        let source = format!("{}:/source:ro", stored.display());
        if let Err(e) = docker(&[
            "run",
            "--rm",
            "--network",
            "none",
            "--pull",
            "never",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--memory",
            "64m",
            "--user",
            "65534:65534",
            "-v",
            &source,
            "--entrypoint",
            "python",
            PYTHON,
            "-I",
            "-B",
            "-c",
            "compile(open('/source','rb').read(),'studio','exec')",
        ]) {
            fs::remove_file(&stored)?;
            return Err(e);
        }
    }
    let mount = format!("{}:/domino-user-app:ro", stored.display());
    let label = format!("domino.file={id}");
    let label_pin = format!("domino.pin={}", pin.unwrap_or(16));
    let pin_mount = format!(
        "{}/.local/state/domino-lab/pin{}:/pin:ro",
        env::var("HOME")?,
        pin.unwrap_or(16)
    );
    let mut args = vec![
        "create",
        "--name",
        name,
        "--label",
        "domino.app=1",
        "--label",
        &label,
        "-v",
        &mount,
        "--network",
        "none",
        "--pull",
        "never",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "32",
        "--memory",
        "64m",
        "--log-opt",
        "max-size=1m",
        "--log-opt",
        "max-file=2",
        "--user",
        "65534:65534",
        "--entrypoint",
        entry,
        &image,
    ];
    if pin.is_some() {
        let i = args.len() - 1;
        args.splice(i..i, ["--label", &label_pin, "-v", &pin_mount]);
    }
    if runtime == "python" {
        args.extend(["-B", "/domino-user-app"])
    }
    if let Some(n) = pin {
        if let Err(e) = lease("reserve", name, id, n) {
            fs::remove_file(stored)?;
            return Err(e);
        }
    }
    if let Err(e) = docker(&args) {
        if let Some(n) = pin {
            lease("release", name, id, n)?;
        }
        fs::remove_file(stored)?;
        return Err(e);
    }
    Ok(())
}
pub(super) fn remove(name: &str) -> Result<()> {
    managed(name)?;
    let id = inspect(name, "{{index .Config.Labels \"domino.file\"}}")?.parse::<u128>()?;
    let pin = inspect(name, "{{index .Config.Labels \"domino.pin\"}}")?
        .parse::<usize>()
        .ok()
        .filter(|p| *p < 16);
    docker(&["rm", "-f", name])?;
    if let Some(n) = pin {
        lease("release", name, id, n)?;
    }
    fs::remove_file(
        Path::new(&env::var("HOME")?)
            .join(".local/share/domino/apps")
            .join(id.to_string()),
    )?;
    Ok(())
}
