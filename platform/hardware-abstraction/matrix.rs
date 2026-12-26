use super::*;
pub(super) fn render(s: &Mind) -> Option<u8> {
    rpc("domino_face", s.mode()).ok().filter(|&n| n == s.mode())
}
