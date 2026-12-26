// Board actions are limited to the Studio namespace and the sandboxed app manager.
// Source bytes are always on stdin. Never interpolate programs into shell text.
use serde_json::{json, Value};
pub fn run(v: &Value) -> Result<Value, String> {
    let name = v["name"].as_str().ok_or("Missing name")?;
    if name.is_empty()
        || name.len() > 20
        || !name.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
    {
        return Err("Use 1–20 letters, digits or hyphens".into());
    }
    let action = v["action"].as_str().ok_or("Action required")?;
    let mut bytes = Vec::new();
    let manager = if let Some(n) = v["pin"].as_u64().filter(|n| *n < 16) {
        format!("DOMINO_PIN={n} /home/arduino/domino/domino-app")
    } else {
        "~/domino/domino-app".into()
    };
    let cmd = match action {
        "build" => {
            let lang = v["runtime"].as_str().ok_or("Select Rust, C or C++")?;
            if !matches!(lang, "c" | "cpp" | "rust") {
                return Err("Select Rust, C or C++".into());
            }
            let image =
                super::compiler::build(v["source"].as_str().ok_or("Missing source")?, lang)?;
            return Ok(
                json!({"result":format!("Built {} byte ARM64 executable",image.len()),"image":image}),
            );
        }
        "list" => format!("{manager} list"),
        "logs" | "start" | "stop" | "remove" => format!("{manager} {action} studio-{name}"),
        "install" | "update" => {
            let runtime = match v["runtime"].as_str() {
                Some("python") => {
                    let src = v["source"].as_str().ok_or("Enter source")?;
                    if src.trim().is_empty() || src.len() > 32768 {
                        return Err("Enter up to 32 KiB of Python".into());
                    }
                    bytes.extend_from_slice(src.as_bytes());
                    "python"
                }
                Some(lang @ ("c" | "cpp" | "rust")) => {
                    bytes = super::compiler::build(
                        v["source"].as_str().ok_or("Missing source")?,
                        lang,
                    )?;
                    "native"
                }
                Some("native") => {
                    bytes = v["binary"]
                        .as_array()
                        .ok_or("Choose a static Linux ARM64 executable")?
                        .iter()
                        .map(|n| {
                            n.as_u64()
                                .and_then(|v| v.try_into().ok())
                                .ok_or("Invalid byte")
                        })
                        .collect::<Result<Vec<u8>, _>>()?;
                    if bytes.len() < 64
                        || !bytes.starts_with(b"\x7fELF\x02\x01")
                        || bytes[18..20] != [183, 0]
                    {
                        return Err("Expected Linux ARM64 ELF".into());
                    }
                    "native"
                }
                _ => return Err("Unknown runtime".into()),
            };
            format!("set -e; tmp=$(mktemp); trap 'rm -f \"$tmp\"' EXIT; cat > \"$tmp\"; {manager} {action} studio-{name} {runtime} \"$tmp\"")
        }
        _ => return Err("Unsupported manager command".into()),
    };
    let out = super::process::run(
        crate::process::adb()
            .map_err(|e| e.to_string())?
            .args(["shell", "-T", &cmd]),
        bytes,
        45,
    )
    .map_err(|e| e.to_string())?;
    if !out.status.success() {
        return Err(String::from_utf8_lossy(&out.stderr)
            .chars()
            .take(512)
            .collect());
    }

    Ok(json!({"result":String::from_utf8_lossy(&out.stdout)}))
}
