pub const COMMANDS: &[&str] = &[
    "status",
    "greet",
    "quiet",
    "resume",
    "forget-learning",
    "more-calm",
    "less-calm",
    "more-curious",
    "less-curious",
    "more-playful",
    "less-playful",
];
pub fn attention(text: &str) -> bool {
    text.to_ascii_lowercase()
        .replace(',', " ")
        .split_whitespace()
        .eq(["domino", "look", "at", "me"])
}
