// UNO Q host-side app manager. No Docker socket is exposed to applications.
use std::{env, fs, path::Path, process::Command, thread, time::Duration};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
const PYTHON: &str = "sha256:bebccc6c4d26e18c475ea66874faa43abdec3668d728a5ece61081e8b267a900";
#[path = "../../system/supervisor/docker.rs"]
mod supervisor;
use supervisor::*;
#[path = "../../system/package-manager/install.rs"]
mod packages;
use packages::*;
fn main() -> Result<()> {
    let a: Vec<_> = env::args().skip(1).collect();
    if a.len() == 1 && a[0] == "list" {
        println!(
            "{}",
            docker(&[
                "ps",
                "-a",
                "--filter",
                "label=domino.app=1",
                "--format",
                "{{.Names}} {{.Status}}"
            ])?
        );
        return Ok(());
    }
    if a.len() < 2
        || a[1].is_empty()
        || a[1].len() > 32
        || !a[1].bytes().all(|c| c.is_ascii_alphanumeric() || c == b'-')
    {
        return Err(
            "use list or install/start/stop/update/logs/remove NAME [python|native FILE]".into(),
        );
    }
    let lock = fs::File::create(Path::new(&env::var("HOME")?).join("domino/manager.lock"))?;
    lock.try_lock()?;
    let name = format!("domino-app-{}", a[1]);
    let n = name.as_str();
    let op = a[0].as_str();
    if op != "install" {
        managed(n)?
    }
    match op {
        "install" if a.len() == 4 => create(n, &a[2], &a[3])?,
        "start" => {
            docker(&["start", n])?;
        }
        "stop" => {
            docker(&["stop", "-t", "1", n])?;
        }
        "remove" => {
            remove(n)?;
        }
        "logs" => println!("{}", docker(&["logs", "--tail", "10", n])?),
        "update" if a.len() == 4 => {
            let staged = format!("{n}.next");
            let old = format!("{n}.previous");
            let running = inspect(n, "{{.State.Running}}")? == "true";
            create(&staged, &a[2], &a[3])?;
            if running {
                docker(&["stop", "-t", "1", n])?;
            }
            docker(&["rename", n, &old])?;
            let attempt = (|| -> Result<()> {
                docker(&["rename", &staged, n])?;
                if running {
                    docker(&["start", n])?;
                    thread::sleep(Duration::from_millis(500));
                    if inspect(n, "{{.State.Running}}")? != "true" {
                        return Err("replacement exited".into());
                    }
                }
                Ok(())
            })();
            if let Err(e) = attempt {
                if inspect(&staged, "{{.Id}}").is_ok() {
                    remove(&staged)?;
                } else {
                    remove(n)?;
                }
                docker(&["rename", &old, n])?;
                if running {
                    docker(&["start", n])?;
                }
                return Err(e);
            }
            remove(&old)?;
        }
        _ => return Err("invalid command".into()),
    }
    Ok(())
}
