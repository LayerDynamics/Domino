use super::*;
pub(super) fn ready() -> Result<()> {
    for i in 0..21 {
        match rpc("domino_attend", 0) {
            Ok(0) => return Ok(()),
            Ok(_) => return Err("unexpected greeting probe".into()),
            Err(e) if i < 20 && e.to_string().contains("method domino_attend not available") => {
                thread::sleep(Duration::from_secs(1))
            }
            Err(e) => return Err(e),
        }
    }
    Err("not ready".into())
}
