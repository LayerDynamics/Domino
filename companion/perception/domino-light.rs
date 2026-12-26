// Optional offline/pipe adapter. Emits transitions only, never writes a profile.
use std::{
    env,
    io::{self, BufRead},
};
#[derive(Default)]
struct Filter {
    last: Option<u64>,
    mode: Option<bool>,
    pending: Option<bool>,
    count: u8,
}
impl Filter {
    fn sample(&mut self, t: u64, raw: Option<u16>, lo: u16, hi: u16) -> Option<&'static str> {
        if let Some(last) = self.last {
            let gap = t.checked_sub(last)?;
            if gap < 5 {
                return None;
            }
            if gap > 15 {
                self.count = 0
            }
        }
        self.last = Some(t);
        let next = match raw {
            Some(n) if n <= lo => false,
            Some(n) if n >= hi && n < u16::MAX => true,
            _ => {
                self.count = 0;
                return None;
            }
        };
        if self.mode == Some(next) {
            self.count = 0;
            return None;
        }
        if self.pending != Some(next) {
            self.pending = Some(next);
            self.count = 0
        }
        self.count += 1;
        if self.count < 3 {
            return None;
        }
        self.mode = Some(next);
        self.count = 0;
        Some(if next { "bright" } else { "dim" })
    }
}
fn thresholds(groups: &[Vec<u16>; 4]) -> Result<(u16, u16), &'static str> {
    if groups.iter().any(|g| g.len() < 12 || g.contains(&65535)) {
        return Err("need 12+ unsaturated samples per group");
    }
    let dark = *groups[..2].iter().flatten().max().unwrap();
    let light = *groups[2..].iter().flatten().min().unwrap();
    let margin = light.saturating_sub(dark) / 3;
    if margin == 0 {
        return Err("insufficient separation; adjust placement or gain");
    }
    Ok((dark + margin, light - margin))
}
fn main() -> Result<(), String> {
    let args: Vec<_> = env::args().skip(1).collect();
    let usage = "use calibrate or DIM BRIGHT";
    let mut groups: [Vec<u16>; 4] = Default::default();
    let mut filter = Filter::default();
    let cal = args == ["calibrate"];
    let (lo, hi) = if cal {
        (0, 0)
    } else {
        if args.len() != 2 {
            return Err(usage.into());
        }
        let a = args[0].parse::<u16>().map_err(|_| usage)?;
        let b = args[1].parse::<u16>().map_err(|_| usage)?;
        if a == 0 || a >= b || b == 65535 {
            return Err(usage.into());
        }
        (a, b)
    };
    for row in io::stdin().lock().lines() {
        let row = row.map_err(|e| e.to_string())?;
        let fields: Vec<_> = row.split_whitespace().collect();
        let err = "expected group or seconds followed by decimal low high bytes";
        let raw = match fields.as_slice() {
            [_, a, b] => Some(u16::from_le_bytes([
                a.parse().map_err(|_| err)?,
                b.parse().map_err(|_| err)?,
            ])),
            [_, "-"] if !cal => None,
            _ => return Err(err.into()),
        };
        if cal {
            let i = fields[0].parse::<usize>().map_err(|_| err)?;
            groups
                .get_mut(i)
                .ok_or("group outside 0..3")?
                .push(raw.unwrap());
        } else {
            let t = fields[0].parse().map_err(|_| err)?;
            if let Some(event) = filter.sample(t, raw, lo, hi) {
                println!("{t} {event}")
            }
        }
    }
    if cal {
        let (a, b) = thresholds(&groups)?;
        println!("{a} {b}")
    }
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn calibration() {
        let mut g = [vec![20; 12], vec![40; 12], vec![340; 12], vec![380; 12]];
        assert_eq!(thresholds(&g), Ok((140, 240)));
        g[1].push(341);
        assert!(thresholds(&g).is_err());
        g[1].pop();
        g[3].push(65535);
        assert!(thresholds(&g).is_err());
        g[3].truncate(11);
        assert!(thresholds(&g).is_err());
    }
    #[test]
    fn transitions() {
        let mut f = Filter::default();
        let trace = [
            90, 90, -1, 90, 90, 90, 200, 300, 200, 330, 65535, 340, 340, 340,
        ];
        let got: Vec<_> = trace
            .into_iter()
            .enumerate()
            .filter_map(|(i, n): (_, i32)| {
                f.sample(i as u64 * 5, n.try_into().ok(), 100, 300)
                    .map(|s| (i, s))
            })
            .collect();
        assert_eq!(got, [(5, "dim"), (13, "bright")]);
        for t in [70, 75, 74, 95, 96, 100] {
            assert_eq!(f.sample(t, Some(50), 100, 300), None)
        }
        assert_eq!(f.sample(105, Some(50), 100, 300), Some("dim"));
    }
}
