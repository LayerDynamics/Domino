use super::*;
use std::collections::BTreeSet;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Profile {
    schema: u32,
    pub mind: mind::Mind,
    pub book: notebook::Book,
    pub subject: Option<String>,
}

impl Profile {
    pub fn new(mind: mind::Mind) -> Self {
        Self {
            schema: 1,
            mind,
            book: Default::default(),
            subject: None,
        }
    }

    pub fn read(path: &Path, mind_only: bool) -> Result<Self> {
        let b = fs::read(path)?;
        let state: Self = if mind_only {
            Self::new(mind::Mind::parse(&b)?)
        } else {
            serde_json::from_slice(&b)?
        };
        if state.schema != 1 {
            return Err("Unsupported profile".into());
        }
        mind::Mind::parse(&serde_json::to_vec(&state.mind)?)?;
        let mind = json!(state.mind);
        for count in [
            &mind["greetings"],
            &mind["idle_events"],
            &mind["learning"]["feedback"],
            &mind["learning"]["encounters"],
        ] {
            if count.as_u64() == Some(u64::MAX) {
                return Err("Invalid profile counters".into());
            }
        }
        // Validate keys and tombstones using the same merge rules as the service.
        let book = json!(state.book);
        let mut validator = notebook::Book::default();
        validator.perform(&json!({"action":"merge","book":book}))?;
        if validator.len() != state.book.len() {
            return Err("Duplicate or deleted note in archive".into());
        }
        let mut ids = BTreeSet::new();
        for note in book["notes"].as_array().unwrap() {
            let id = note["id"].as_u64().unwrap();
            if id == 0 || id > book["next_note"].as_u64().unwrap() || !ids.insert(id) {
                return Err("Invalid local note ID".into());
            }
        }
        Ok(state)
    }

    pub fn commit(&self, path: &Path, export: bool) -> Result<()> {
        let parent = path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."));
        let staging = parent.join(format!(".domino-{:016x}.pending", random()?));
        let mut f = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&staging)?;
        let mut publish = || -> Result<()> {
            f.write_all(&serde_json::to_vec(self)?)?;
            f.sync_all()?;
            if export {
                // Publish the complete file atomically without replacing an existing export.
                fs::hard_link(&staging, path)?;
                fs::remove_file(&staging)?;
            } else {
                fs::rename(&staging, path)?;
            }
            File::open(parent)?.sync_all()?;
            Ok(())
        };
        let result = publish();
        if result.is_err() {
            let _ = fs::remove_file(&staging);
        }
        result
    }
}
