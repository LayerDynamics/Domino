// Local trusted native programs only. No network installation or elevated privileges.
use std::{
    env,
    fs::{self, File},
    io::{Read, Write},
    os::unix::fs::PermissionsExt,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    time::{Duration, Instant},
};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
fn key(s: &str) -> Result<&str> {
    if s.is_empty()
        || s.len() > 64
        || !s
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
    {
        return Err("invalid identifier".into());
    }
    Ok(s)
}
fn read_sensor(zone: &str) -> Result<i32> {
    let mut matches = Vec::new();
    for entry in fs::read_dir("/sys/class/thermal")? {
        let path = entry?.path();
        if path
            .file_name()
            .unwrap()
            .to_string_lossy()
            .starts_with("thermal_zone")
            && fs::read_to_string(path.join("type")).is_ok_and(|s| s.trim() == zone)
        {
            matches.push(path);
        }
    }
    let [path] = matches.as_slice() else {
        return Err("missing or ambiguous thermal zone".into());
    };
    let raw = fs::read_to_string(path.join("temp"))?
        .trim()
        .parse::<i32>()?;
    if fs::read_to_string(path.join("type"))?.trim() != zone {
        return Err("zone changed".into());
    }
    Ok(raw)
}
fn invoke(file: &Path, args: &[&str]) -> Result<String> {
    let (reader, writer) = std::os::unix::net::UnixStream::pair()?;
    reader.set_read_timeout(Some(Duration::from_millis(100)))?;
    let mut child = Command::new(file)
        .args(args)
        .env_clear()
        .stdin(Stdio::null())
        .stdout(Stdio::from(std::os::fd::OwnedFd::from(writer)))
        .spawn()?;
    let start = Instant::now();
    while child.try_wait()?.is_none() {
        if start.elapsed() > Duration::from_secs(2) {
            let _ = child.kill();
            child.wait()?;
            return Err("decoder timeout".into());
        }
        std::thread::sleep(Duration::from_millis(5));
    }
    if !child.wait()?.success() {
        return Err("decoder failed".into());
    }
    let mut s = String::new();
    reader.take(257).read_to_string(&mut s)?;
    if s.len() > 256 || s.trim().is_empty() || s.trim().chars().any(char::is_control) {
        return Err("invalid decoder output".into());
    }
    Ok(s.trim().into())
}
fn main() -> Result<()> {
    let root = match env::var_os("DOMINO_DRIVERS") {
        Some(p) => PathBuf::from(p),
        None => PathBuf::from(env::var("HOME")?).join(".local/share/domino/drivers"),
    };
    fs::create_dir_all(&root)?;
    let root = root.canonicalize()?;
    let guard = File::options()
        .create(true)
        .truncate(false)
        .write(true)
        .open(root.join(".lock"))?;
    guard.lock()?;
    let args: Vec<_> = env::args().skip(1).collect();
    let a: Vec<_> = args.iter().map(String::as_str).collect();
    if a == ["list"] {
        for e in fs::read_dir(&root)? {
            let p = e?.path();
            if p.extension().is_some_and(|ext| ext == "driver") {
                println!(
                    "{} {}",
                    p.file_stem().unwrap().to_string_lossy(),
                    fs::read_to_string(p.with_extension("binding"))
                        .unwrap_or_else(|_| "unbound".into())
                )
            }
        }
        return Ok(());
    }
    let name = key(a.get(1).ok_or("expected command and driver name")?)?;
    let file = root.join(format!("{name}.driver"));
    let binding = file.with_extension("binding");
    let temp = file.with_extension("pending");
    match a.as_slice(){
  ["install",_,src]=>{
   if file.try_exists()? {return Err("already installed".into())}
   let result=(||->Result<()>{
    if !fs::metadata(src)?.is_file(){return Err("expected executable file".into())}
    fs::copy(src,&temp)?;
    fs::set_permissions(&temp,fs::Permissions::from_mode(0o700))?;
    if invoke(&temp,&["identify"])?!="domino.thermal/1"{return Err("wrong decoder protocol".into())}
    File::open(&temp)?.sync_all()?;
    fs::rename(&temp,&file)?;
    Ok(())
   })();
   if result.is_err(){let _=fs::remove_file(&temp);}
   result?;
   println!("installed {name}");
  }
  _ if !file.is_file()=>return Err("unknown driver".into()),
  ["bind",_,zone]=>{
    if binding.try_exists()?{return Err("detach first".into())}
    let raw=read_sensor(key(zone)?)?;
    invoke(&file,&["decode",&raw.to_string(),"1"])?;
    save(&binding,&format!("{zone} 1 on"))?;
    println!("bound {name} to {zone}");
  }
  ["detach",_]=>{fs::remove_file(binding)?;println!("detached {name}");}
  ["remove",_]=>{
    if binding.try_exists()?{return Err("driver in use".into())}
    fs::remove_file(file)?;println!("removed {name}");
  }
  ["read",_] | ["configure",_,_,_]=>{
    let line=fs::read_to_string(&binding)?;
    let fields:Vec<_>=line.split_whitespace().collect();
    let [zone,gain,state]=fields.as_slice() else{return Err("invalid binding".into())};
    if a[0]=="configure" {
      let g=a[2].parse::<u8>()?;
      if !(1..=8).contains(&g)||!matches!(a[3],"on"|"off"){return Err("expected gain 1..8 and on/off".into())}
      save(&binding,&format!("{zone} {g} {}",a[3]))?;
      println!("configured {name} {g} {}",a[3]);
    }else{
      if *state!="on"{return Err("disabled".into())}
      let raw=read_sensor(key(zone)?)?;
      let value=invoke(&file,&["decode",&raw.to_string(),gain])?;
      println!("{name} {zone} raw {raw} gain {gain} decoded {value}");
    }
  }
  _=>return Err("expected list, install NAME FILE, bind NAME ZONE, configure NAME GAIN on|off, read NAME, detach NAME or remove NAME".into())
 }
    File::open(root)?.sync_all()?;
    Ok(())
}
fn save(path: &Path, s: &str) -> Result<()> {
    let t = path.with_extension("config-pending");
    let mut f = File::create(&t)?;
    f.write_all(s.as_bytes())?;
    f.sync_all()?;
    fs::rename(t, path)?;
    Ok(())
}
