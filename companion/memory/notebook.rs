// Notes are immutable. Each creation gets an independent ID even when offline.
// A tombstone wins over every copy. Never discard one based on a wall clock.
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{collections::BTreeSet, io::Read};
#[derive(Serialize, Deserialize, Clone)]
struct Note {
    id: u64,
    text: String,
    #[serde(default)]
    uid: String,
    #[serde(default)]
    created_ms: u64,
}
#[derive(Default, Clone, Serialize, Deserialize)]
pub struct Book {
    notes: Vec<Note>,
    #[serde(default)]
    next_note: u64,
    #[serde(default)]
    deleted: BTreeSet<String>,
}
fn uid() -> Result<String, String> {
    let mut b = [0u8; 16];
    std::fs::File::open("/dev/urandom")
        .and_then(|mut f| f.read_exact(&mut b))
        .map_err(|e| e.to_string())?;
    Ok(format!("{:032x}", u128::from_be_bytes(b)))
}
impl Book {
    pub fn len(&self) -> usize {
        self.notes.len()
    }
    fn insert(&mut self, text: &str, key: String, created_ms: u64) -> Result<(), String> {
        if self.notes.len() >= 128 {
            return Err("Note limit reached".into());
        }
        if text.trim().is_empty() || text.len() > 512 {
            return Err("Enter 1–512 bytes".into());
        }
        self.next_note = self.next_note.checked_add(1).ok_or("ID limit")?;
        self.notes.push(Note {
            id: self.next_note,
            text: text.into(),
            uid: key,
            created_ms,
        });
        self.notes
            .sort_by(|a, b| (a.created_ms, &a.uid).cmp(&(b.created_ms, &b.uid)));
        Ok(())
    }
    pub fn perform(&mut self, v: &Value) -> Result<Value, String> {
        for n in &mut self.notes {
            if n.uid.is_empty() {
                n.uid = uid()?
            }
        }
        self.notes
            .sort_by(|a, b| (a.created_ms, &a.uid).cmp(&(b.created_ms, &b.uid)));
        let msg = v["message"].as_str().unwrap_or("").trim();
        match v["action"].as_str().unwrap_or("") {
            "save" => self.insert(
                msg,
                uid()?,
                std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .unwrap_or_default()
                    .as_millis() as u64,
            )?,
            "list" => {}
            "search" if !msg.is_empty() => {
                return Ok(json!(self
                    .notes
                    .iter()
                    .filter(|n| n.text.to_lowercase().contains(&msg.to_lowercase()))
                    .collect::<Vec<_>>()))
            }
            "correct" => {
                // Keep the old note if validation or ID allocation fails. A
                // replacement gets its own UID and tombstones the old copy.
                let mut updated = self.clone();
                let key = v["uid"]
                    .as_str()
                    .filter(|s| !s.is_empty())
                    .ok_or("Missing note identity")?;
                updated.perform(&json!({"action":"forget","id":v["id"],"uid":key}))?;
                updated.perform(&json!({"action":"save","message":msg}))?;
                *self = updated;
            }
            "forget" => {
                let i = self
                    .notes
                    .iter()
                    .position(|n| {
                        Some(n.id) == v["id"].as_u64()
                            && v["uid"].as_str().is_none_or(|k| n.uid == k)
                    })
                    .ok_or("Note no longer exists")?;
                self.deleted.insert(self.notes.remove(i).uid);
            }
            "merge" => {
                let other: Book =
                    serde_json::from_value(v["book"].clone()).map_err(|_| "Invalid notebook")?;
                let valid = |k: &str| {
                    k.len() == 32
                        && k.bytes()
                            .all(|x| x.is_ascii_hexdigit() && !x.is_ascii_uppercase())
                };
                if other.notes.len() > 128 || other.deleted.iter().any(|k| !valid(k)) {
                    return Err("Invalid notebook keys".into());
                }
                self.deleted.extend(other.deleted);
                self.notes.retain(|n| !self.deleted.contains(&n.uid));
                for n in other.notes {
                    if !valid(&n.uid) {
                        return Err("Invalid note ID".into());
                    }
                    if self.deleted.contains(&n.uid) {
                        continue;
                    }
                    if let Some(existing) = self.notes.iter().find(|e| e.uid == n.uid) {
                        if existing.text != n.text || existing.created_ms != n.created_ms {
                            return Err("Conflicting note contents".into());
                        }
                    } else {
                        self.insert(&n.text, n.uid, n.created_ms)?
                    }
                }
                return Ok(json!(self));
            }
            _ => return Err("Unknown action or empty search".into()),
        }
        Ok(json!(self.notes))
    }
}

#[test]
fn concurrent_order() {
    let mut left = Book::default();
    let mut right = Book::default();
    for i in 0..8 {
        let side = if i % 2 == 0 { &mut left } else { &mut right };
        side.insert(&format!("entry {i}"), format!("{i:032x}"), 100 + i / 2)
            .unwrap();
    }
    for _ in 0..2 {
        let old = left.clone();
        left.perform(&json!({"action":"merge","book":right}))
            .unwrap();
        right
            .perform(&json!({"action":"merge","book":old}))
            .unwrap();
    }
    let context = |b: &Book| {
        b.notes
            .iter()
            .rev()
            .take(4)
            .map(|n| n.text.clone())
            .collect::<Vec<_>>()
    };
    assert_eq!(context(&left), context(&right));
    assert_eq!(
        context(&right),
        ["entry 7", "entry 6", "entry 5", "entry 4"]
    );
}

#[cfg(test)]
mod correction_tests {
    use super::*;
    #[test]
    fn stale_copies_cannot_undo_an_edit() {
        let mut book = Book::default();
        let note = book
            .perform(&json!({"action":"save","message":"first"}))
            .unwrap()[0]
            .clone();
        let old = json!(book);
        let mut edit = json!({"action":"correct","id":note["id"],"uid":note["uid"],"message":"  "});
        assert!(book.perform(&edit).is_err());
        assert_eq!(old, json!(book));
        edit["message"] = json!("updated");
        book.perform(&edit).unwrap();
        assert!(book.perform(&edit).is_err());
        book.perform(&json!({"action":"merge","book":old})).unwrap();
        assert_eq!(book.len(), 1);
        assert_eq!(book.notes[0].text, "updated");
    }
}
