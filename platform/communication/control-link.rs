//! Linux/macOS read-only Control health probe. No motion opcodes.
use serde::{Deserialize, Serialize};
use std::{
    env,
    fs::{File, OpenOptions},
    io::{self, Read, Write},
    os::unix::{fs::OpenOptionsExt, io::AsRawFd},
    thread,
    time::{Duration, Instant},
};

#[derive(Deserialize, Serialize, Debug)]
struct Status {
    boot: u32,
    count: u32,
    missed: u32,
    peer: bool,
    peer_boot: u16,
    peer_seq: u16,
}
struct Link(File, libc::termios);
impl Drop for Link {
    fn drop(&mut self) {
        // The file descriptor remains owned until after Drop.
        unsafe {
            libc::tcsetattr(self.0.as_raw_fd(), libc::TCSANOW, &self.1);
        }
    }
}
fn check(rc: libc::c_int) -> io::Result<()> {
    if rc < 0 {
        Err(io::Error::last_os_error())
    } else {
        Ok(())
    }
}
impl Link {
    fn open(path: &str) -> io::Result<Self> {
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .custom_flags(libc::O_NOCTTY | libc::O_NONBLOCK)
            .open(path)?;
        let fd = file.as_raw_fd();
        // tcgetattr initializes the storage before use. Preserve the previous
        // settings for the next owner even on invalid frames or timeouts.
        unsafe {
            let mut attrs = std::mem::MaybeUninit::uninit();
            check(libc::tcgetattr(fd, attrs.as_mut_ptr()))?;
            let previous = attrs.assume_init();
            let mut raw = previous;
            libc::cfmakeraw(&mut raw);
            raw.c_cflag &= !(libc::CSTOPB | libc::CRTSCTS);
            raw.c_cflag |= libc::CLOCAL | libc::CREAD;
            check(libc::cfsetspeed(&mut raw, libc::B115200))?;
            check(libc::tcsetattr(fd, libc::TCSANOW, &raw))?;
            Ok(Link(file, previous))
        }
    }
    fn query(&mut self) -> io::Result<Status> {
        // Discard buffered reports from previous sessions on this dedicated port.
        unsafe {
            check(libc::tcflush(self.0.as_raw_fd(), libc::TCIFLUSH))?;
        }
        self.0.write_all(b"?")?;
        let deadline = Instant::now() + Duration::from_millis(750);
        let mut frame = Vec::new();
        let mut buf = [0; 128];
        while Instant::now() < deadline {
            match self.0.read(&mut buf) {
                Ok(0) => {
                    return Err(io::Error::new(
                        io::ErrorKind::UnexpectedEof,
                        "Control disconnected",
                    ))
                }
                Ok(n) => {
                    for &byte in &buf[..n] {
                        if byte == b'\n' {
                            return serde_json::from_slice(&frame)
                                .map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e));
                        }
                        if frame.len() >= 256 {
                            return Err(io::Error::new(
                                io::ErrorKind::InvalidData,
                                "oversized reply",
                            ));
                        }
                        frame.push(byte);
                    }
                }
                Err(e) if e.kind() == io::ErrorKind::WouldBlock => {
                    thread::sleep(Duration::from_millis(5))
                }
                Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
                Err(e) => return Err(e),
            }
        }
        Err(io::Error::new(io::ErrorKind::TimedOut, "Control timeout"))
    }
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args().skip(1);
    let path = args
        .next()
        .ok_or("usage: domino-link SERIAL_PORT [samples]")?;
    let n = args.next().unwrap_or_else(|| "2".into()).parse::<u32>()?;
    if n == 0 || n > 3600 || args.next().is_some() {
        return Err("choose 1 to 3600 samples".into());
    }
    let mut link = Link::open(&path)?;
    let mut prev: Option<Status> = None;
    for i in 0..n {
        if i > 0 {
            thread::sleep(Duration::from_millis(300));
        }
        let st = link.query()?;
        println!("{}", serde_json::to_string(&st)?);
        if !st.peer {
            return Err("motion peer offline".into());
        }
        if let Some(last) = prev {
            if last.boot != st.boot || last.peer_boot != st.peer_boot {
                return Err("controller rebooted".into());
            }
            if !(1..=i32::MAX as u32).contains(&st.count.wrapping_sub(last.count)) {
                return Err("stale controller counter".into());
            }
            if st.missed != last.missed {
                return Err("missed controller tick".into());
            }
        }
        prev = Some(st);
    }
    Ok(())
}
