// Linux user LED only. Never claim an active trigger. No external GPIO here.
use std::{fs, io, path::Path, time::Duration};
pub fn pulse() -> io::Result<()> {
    let dir = Path::new("/sys/class/leds/unoq:user-blue1");
    let led = dir.join("brightness");
    let read = || fs::read_to_string(&led).map(|x| x.trim().to_string());
    let initial = read()?;
    if initial != "0" || !fs::read_to_string(dir.join("trigger"))?.contains("[none]") {
        return Err(io::Error::other("Blue user LED already in use"));
    }
    fs::write(&led, "1")?;
    let during = read();
    std::thread::sleep(Duration::from_millis(450));
    fs::write(&led, "0")?;
    let end = read()?;
    let during = during?;
    if during == "0" || end != "0" {
        return Err(io::Error::other("LED readback mismatch"));
    }
    println!("{initial} → {during} → {end}");
    Ok(())
}
