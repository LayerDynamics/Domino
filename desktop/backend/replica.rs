#[path = "../../companion/memory/notebook.rs"]
mod notebook;
use super::*;
use notebook::Book;
use std::os::unix::fs::OpenOptionsExt;
pub(super) fn run(v: &Value) -> R<Value> {
    let dir = super::super::lab::local::directory();
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let lock = fs::File::create(dir.join("notebook.lock")).map_err(|e| e.to_string())?;
    lock.try_lock().map_err(|_| "Notebook busy")?;
    let path = dir.join("notebook.json");
    let tmp = path.with_extension("pending");
    // Under the notebook lock, only regular files can be snapshots.
    for file in [&path, &tmp] {
        match file.symlink_metadata() {
            Ok(meta) if !meta.is_file() => return Err("Expected a regular notebook file".into()),
            Ok(_) => (),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            Err(e) => return Err(e.to_string()),
        }
    }
    let mut book = match fs::read(&path) {
        Ok(bytes) => serde_json::from_slice(&bytes)
            .map_err(|_| "Invalid local notebook, refusing to overwrite")?,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Book::default(),
        Err(e) => return Err(e.to_string()),
    };
    let result = if v["action"] == "sync" {
        let r = super::super::lab::request(json!({"op":"memory","action":"merge","book":book}));
        if let Some(e) = r["error"].as_str() {
            return Err(e.to_owned());
        }
        book.perform(&json!({"action":"merge","book":r["result"]}))?;
        book.perform(&json!({"action":"list"}))?
    } else {
        book.perform(v)?
    };
    let persist = || -> std::io::Result<()> {
        // Discard an interrupted staging file without writing through its links.
        if let Err(e) = fs::remove_file(&tmp) {
            if e.kind() != std::io::ErrorKind::NotFound {
                return Err(e);
            }
        }
        let mut file = fs::OpenOptions::new()
            .write(true)
            .mode(0o600)
            .create_new(true)
            .open(&tmp)?;
        serde_json::to_writer(&mut file, &book)?;
        file.sync_all()?;
        fs::rename(&tmp, &path)?;
        fs::File::open(dir)?.sync_all()
    };
    persist().map_err(|e| e.to_string())?;
    Ok(json!({"result":result,"count":book.len()}))
}
