// Local categorical sampling of behavioral weights. No language model required.
pub(super) fn sample(w: [f64; 3], draw: f64) -> usize {
    let pick = draw * w.iter().sum::<f64>();
    if pick < w[0] {
        0
    } else if pick < w[0] + w[1] {
        1
    } else {
        2
    }
}
