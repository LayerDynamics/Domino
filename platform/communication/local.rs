pub fn directory() -> std::path::PathBuf {
    std::env::var_os("DOMINO_LAB")
        .map(std::path::PathBuf::from)
        .unwrap_or_else(|| {
            std::path::PathBuf::from(std::env::var_os("HOME").unwrap())
                .join(".local/state/domino-lab")
        })
}
pub fn call(v: &serde_json::Value) -> std::io::Result<serde_json::Value> {
    use std::{os::unix::net::UnixStream, time::Duration};
    let mut socket = UnixStream::connect(directory().join("devices.sock"))?;
    socket.set_read_timeout(Some(Duration::from_secs(5)))?;
    serde_json::to_writer(&mut socket, v)?;
    socket.shutdown(std::net::Shutdown::Write)?;
    Ok(serde_json::from_reader(socket)?)
}
