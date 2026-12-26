use super::*;
pub(super) fn save(path: &Path, mind: &Mind) -> Result<()> {
    let tmp = path.with_extension("tmp");
    let mut f = File::create(&tmp)?;
    serde_json::to_writer(&mut f, mind)?;
    f.sync_all()?;
    fs::rename(tmp, path)?;
    File::open(path.parent().ok_or("missing state dir")?)?.sync_all()?;
    Ok(())
}
pub(super) fn load(path: &Path) -> Result<Mind> {
    match fs::read(path) {
        Ok(b) => Mind::parse(&b),
        Err(e) if e.kind() == ErrorKind::NotFound => {
            let s = Mind::new(now(), random()?);
            save(path, &s)?;
            Ok(s)
        }
        Err(e) => Err(e.into()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn diverging_identities() -> Result<()> {
        let dir = std::env::temp_dir().join(format!("mind-{}-{}", std::process::id(), random()?));
        fs::create_dir(&dir)?;
        let mut choices = Vec::new();
        for signal in ["more-curious", "less-curious"] {
            let path = dir.join(format!("{signal}.json"));
            let mut s = Mind::new(1, 15);
            for t in [60, 90, 120, 150, 180] {
                assert_eq!(s.apply(signal, t, true)?, Some("saved"));
                for stale in [t - 1, t, t + 29] {
                    assert_eq!(s.apply(signal, stale, true)?, Some("cooldown"));
                }
            }
            save(&path, &s)?;
            fs::write(path.with_extension("tmp"), br#"{"version":"#)?;
            let mut recovered = load(&path)?;
            assert_eq!(recovered.view(200), s.view(200));
            recovered.autonomous_step(201, 0.5);
            save(&path, &recovered)?;
            let mut recovered = load(&path)?;
            let reason = recovered.view(201)["decisions"][0][2]
                .as_str()
                .unwrap()
                .to_owned();
            assert!(
                reason.contains("same draw without feedback: curious"),
                "{reason}"
            );
            println!("{reason}");
            let v = recovered.view(201);
            println!(
                "{signal}: weights={} choice={}",
                v["profile"]["weights"], v["mood"]
            );
            choices.push(v["mood"].clone());
            recovered.apply("forget-learning", 202, true)?;
            save(&path, &recovered)?;
            let reset = load(&path)?.view(203);
            assert_eq!(reset["profile"]["feedback"], 0);
            assert_eq!(reset["curiosity"], 50);
            assert_eq!(reset["profile"]["episodes"], json!([]));
        }
        assert_eq!(choices, [json!("curious"), json!("calm")]);
        fs::remove_dir_all(dir)?;
        Ok(())
    }
}
