use super::*;
impl Mind {
    pub fn mode(&self) -> u8 {
        if self.quiet {
            5
        } else {
            match self.mood.as_str() {
                "curious" => 2,
                "playful" => 3,
                "resting" => 4,
                _ => 1,
            }
        }
    }
}
