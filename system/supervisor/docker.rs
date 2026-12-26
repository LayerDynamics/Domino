use super::*;
pub(super) fn docker(args: &[&str]) -> Result<String> {
    let out = Command::new("docker").args(args).output()?;
    if !out.status.success() {
        return Err(String::from_utf8_lossy(&out.stderr).into_owned().into());
    }
    Ok(String::from_utf8(out.stdout)?.trim().into())
}
pub(super) fn inspect(name: &str, format: &str) -> Result<String> {
    docker(&["inspect", "-f", format, name])
}
pub(super) fn managed(name: &str) -> Result<()> {
    if inspect(name, "{{index .Config.Labels \"domino.app\"}}")? != "1" {
        return Err("unmanaged container".into());
    }
    Ok(())
}
