use super::*;
pub(super) fn rpc(method: &str, value: u8) -> Result<u8> {
    Ok(rpc_word(method, value)?.try_into()?)
}
pub(super) fn rpc_word(method: &str, value: u8) -> Result<u32> {
    let mut s = UnixStream::connect("/run/arduino-router.sock")?;
    s.set_read_timeout(Some(Duration::from_secs(3)))?;
    s.set_write_timeout(Some(Duration::from_secs(2)))?;
    s.write_all(&rmp_serde::to_vec(&(0, 1, method, [value]))?)?;
    let (kind, id, error, reply): (u8, u32, Value, Value) = rmp_serde::from_read(s)?;
    if kind != 1 || id != 1 || !error.is_null() {
        return Err(format!("RPC {method}: {error}").into());
    }
    Ok(reply.as_u64().ok_or("invalid RPC result")?.try_into()?)
}
