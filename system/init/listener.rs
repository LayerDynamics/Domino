use super::*;
pub(super) fn initialize(path: &Path) -> Result<(File, Mind, UnixListener)> {
    let lock = File::create("/state/owner.lock")?;
    lock.try_lock()?;
    let s = load(path)?;
    if Path::new(SOCK).exists() {
        fs::remove_file(SOCK)?;
    }
    let listener = UnixListener::bind(SOCK)?;
    listener.set_nonblocking(true)?;
    Ok((lock, s, listener))
}
