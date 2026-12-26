// Desktop feasibility check using the dimensions of envelope.py and neck_study.py.
// All results describe a sagittal section. No motion commands or actuator approvals.
use serde_json::{json, Value};
pub fn evaluate(v: &Value) -> Result<Value, String> {
    let field = |key: &str, lo: f64, hi: f64| {
        v[key]
            .as_f64()
            .filter(|n| (lo..=hi).contains(n))
            .ok_or_else(|| format!("{key} must be in {lo}..{hi}"))
    };
    let x = field("forward_mm", -136., 136.)?;
    let z = field("height_mm", 60., 250.)?;
    let pitch = field("pitch_deg", -90., 90.)?.to_radians();
    let mass = field("mass_g", 1., 3000.)? / 1000.;
    let offset = field("com_mm", -100., 100.)?;
    let radius = x.hypot(z - 60.);
    if !(0.001..136.).contains(&radius) {
        return Err("Outside reach or singular linkage".into());
    }
    let shoulder = (z - 60.).atan2(x) + (radius / 136.).acos();
    let ex = 68. * shoulder.cos();
    let ez = 60. + 68. * shoulder.sin();
    let fore = (z - ez).atan2(x - ex);
    let mut bottom = f64::INFINITY;
    let mut extent: f64 = 0.;
    for i in [-43., 43.] {
        for j in [-47., 47.] {
            extent = extent.max((x + i * pitch.cos() - j * pitch.sin()).abs());
            bottom = bottom.min(z + i * pitch.sin() + j * pitch.cos());
        }
    }
    if bottom < 82. || bottom < 96. && extent >= 46. {
        return Err("Head intersects the body outside the sleep recess".into());
    }
    let force = mass * 9.81;
    let dx = offset * pitch.cos();
    let torque = |arm: f64| force * arm.abs() / 1000.;
    let wrist = torque(dx);
    Ok(json!({"result":{
        "joints_deg":[shoulder.to_degrees(),(fore-shoulder).to_degrees(),(pitch-fore).to_degrees()],
        "elbow_mm":[ex,ez],"head_bottom_mm":bottom,
        "gravity_Nm":[torque(x+dx),torque(x+dx-ex),wrist],
        "pitch_2x_within_estimate":2.*wrist<=0.104,
        "one_axis_stall_W":5.*1.47
    }}))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn envelope() {
        for (x, z, a) in [(0, 131, 0), (0, 160, 0), (18, 177, 15), (0, 190, 0)] {
            let mut v =
                json!({"forward_mm":x,"height_mm":z,"pitch_deg":a,"mass_g":450,"com_mm":10});
            let out = evaluate(&v).unwrap();
            let joint = |i: usize| {
                out["result"]["joints_deg"][i]
                    .as_f64()
                    .unwrap()
                    .to_radians()
            };
            let upper = joint(0);
            let lower = upper + joint(1);
            assert!((68. * (upper.cos() + lower.cos()) - x as f64).abs() < 1e-6);
            assert!((60. + 68. * (upper.sin() + lower.sin()) - z as f64).abs() < 1e-6);
            assert!((lower + joint(2) - (a as f64).to_radians()).abs() < 1e-6);
            assert_eq!(out["result"]["pitch_2x_within_estimate"], true);
            v["com_mm"] = json!(35);
            assert_eq!(
                evaluate(&v).unwrap()["result"]["pitch_2x_within_estimate"],
                false
            );
        }
    }
}

#[path = "../electronics/neck_supply.rs"]
mod supply;

// Sweep Cartesian center and absolute pitch. Keep the wrist angle independent
// from the elbow. A rejected sample invalidates the entire path.
pub fn sweep(v: &Value) -> Result<Value, String> {
    let mut pose = v.clone();
    let target = |k: &str| v[k].as_f64().ok_or_else(|| format!("Missing {k}"));
    let link = target("link_g")?;
    if !(0.0..=2000.).contains(&link) {
        return Err("Invalid mass per link".into());
    }
    let end = [
        target("forward_mm")?,
        target("height_mm")?,
        target("pitch_deg")?,
    ];
    let idle = [0., 160., 0.];
    let route = if v["cycle"] == true {
        vec![
            [0., 131., 0.],
            idle,
            [18., 177., 15.],
            [0., 190., 0.],
            idle,
            [0., 131., 0.],
        ]
    } else {
        vec![idle, end]
    };
    let mut peak = [0_f64; 3];
    let mut worst = [0; 3];
    let mut low = [f64::INFINITY; 3];
    let mut high = [f64::NEG_INFINITY; 3];
    let mut frames = Vec::new();
    let mut max_height = 0_f64;
    for (seg, pair) in route.windows(2).enumerate() {
        for i in 0..=100 {
            if seg > 0 && i == 0 {
                continue;
            }
            let t = i as f64 / 100.;
            let [x, z, a] = std::array::from_fn(|k| pair[0][k] + (pair[1][k] - pair[0][k]) * t);
            pose["forward_mm"] = json!(x);
            pose["height_mm"] = json!(z);
            pose["pitch_deg"] = json!(a);
            let r = evaluate(&pose).map_err(|e| format!("Segment {} at {i}% · {e}", seg + 1))?;
            let f = &r["result"];
            let ex = f["elbow_mm"][0].as_f64().unwrap();
            let dx = target("com_mm")? * a.to_radians().cos();
            let m = target("mass_g")?;
            // Uniform link centroids at their midpoints. Sum signed moments
            // about each pivot before taking absolute load.
            let moments = [
                m * (x + dx) + link * (ex + x / 2.),
                m * (x + dx - ex) + link * (x - ex) / 2.,
                m * dx,
            ];
            for j in 0..3 {
                let moment = moments[j].abs() * 9.81e-6;
                if moment > peak[j] {
                    peak[j] = moment;
                    worst[j] = 100 * seg + i;
                }
                let deg = f["joints_deg"][j].as_f64().unwrap();
                low[j] = low[j].min(deg);
                high[j] = high[j].max(deg);
            }
            max_height = max_height.max(2. * z - f["head_bottom_mm"].as_f64().unwrap());
            if i % 5 == 0 {
                frames.push(json!([ex, f["elbow_mm"][1], x, z, a]))
            }
        }
    }
    Ok(
        json!({"result":{"samples":100*(route.len()-1)+1,"frames":frames,"peak_nm":peak,"worst_sample":worst,"min_deg":low,"max_deg":high,"max_height_mm":max_height,"supply":supply::screen(v,peak)?}}),
    )
}
