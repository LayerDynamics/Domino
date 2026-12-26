// Translation-independent 4x4 silhouette. Only the bit mask crosses into memory.
pub fn silhouette(pixels: &[u8], threshold: u8) -> Option<u16> {
    if pixels.len() != 1024 || threshold == 0 {
        return None;
    }
    let mut pts = Vec::new();
    for (i, &v) in pixels.iter().enumerate() {
        if v >= threshold {
            pts.push((i % 32, i / 32))
        }
    }
    if pts.len() < 9 || pts.len() > 900 {
        return None;
    }
    let x = pts.iter().map(|p| p.0).min()?;
    let y = pts.iter().map(|p| p.1).min()?;
    let n = (pts.iter().map(|p| p.0).max()? - x).max(pts.iter().map(|p| p.1).max()? - y) + 1;
    let mut bits = 0;
    for (a, b) in pts {
        bits |= 1 << ((a - x) * 4 / n + 4 * ((b - y) * 4 / n))
    }
    Some(bits)
}
#[test]
fn translation() {
    let square = |offset: usize| {
        let mut p = [0; 1024];
        for x in 0..5 {
            for y in 0..5 {
                p[offset + x + 32 * y] = 255;
            }
        }
        silhouette(&p, 150)
    };
    assert_eq!(square(0), Some(65535));
    assert_eq!(square(0), square(430));
    assert_eq!(silhouette(&[255; 1024], 150), None);
}
