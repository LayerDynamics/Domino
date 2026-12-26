// Each app gets at most one directory mounted read-only. The socket exposes
// a byte protocol and never forwards arbitrary commands to the board or lab.
use super::*;
use std::{
    io::{Read, Write},
    os::unix::{fs::PermissionsExt, net::UnixListener},
    time::Duration,
};
pub fn listen() -> std::io::Result<()> {
    for pin in 0..16 {
        let dir = local::directory().join(format!("pin{pin}"));
        fs::create_dir_all(&dir)?;
        fs::set_permissions(&dir, fs::Permissions::from_mode(0o711))?;
        let path = dir.join("io");
        if path.exists() {
            fs::remove_file(&path)?
        }
        let socket = UnixListener::bind(&path)?;
        fs::set_permissions(path, fs::Permissions::from_mode(0o666))?;
        std::thread::spawn(move || {
            for mut client in socket.incoming().flatten() {
                let _ = client.set_read_timeout(Some(Duration::from_millis(150)));
                let mut byte = [0];
                if client.read_exact(&mut byte).is_err() {
                    continue;
                }
                let result = (|| -> Result<u8, String> {
                    let mut server = SERVER.get().unwrap().lock().unwrap();
                    if server.failure.is_some() {
                        return Err("Storage fault".into());
                    }
                    let mut candidate = server.state.clone();
                    let value = candidate.granted(pin, byte[0])?;
                    if byte[0] != b'?' {
                        server.commit(candidate)?;
                        if !server.state.powered() {
                            return Err("Power tripped".into());
                        }
                    }
                    Ok(value)
                })()
                .unwrap_or(b'!');
                let _ = client.write_all(&[result]);
                std::thread::sleep(Duration::from_millis(20));
            }
        });
    }
    Ok(())
}
