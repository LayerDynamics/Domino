// Screening only. Current and torque are independent user-entered assumptions.
// The defaults follow the existing XL330 single-axis worksheet.
use serde_json::{json, Value};
pub fn screen(v: &Value, peak: [f64; 3]) -> Result<Value, String> {
    let read = |key: &str, lo: f64, hi: f64| {
        v[key]
            .as_f64()
            .filter(|x| (lo..=hi).contains(x))
            .ok_or_else(|| format!("{key} outside {lo}–{hi}"))
    };
    let loop_ohms = read("loop_mohm", 0., 2000.)? / 1000.;
    let limit = read("rail_a", 0.01, 100.)?;
    let mut current = 0.;
    let mut axes = Vec::new();
    for (i, name) in ["base", "elbow", "wrist"].iter().enumerate() {
        let torque = read(&format!("{name}_nm"), 0.001, 100.)?;
        current += read(&format!("{name}_a"), 0.001, 50.)?;
        let need = peak[i] * 2.;
        axes.push(json!({"joint":name,"required_nm":need,"margin_nm":torque-need,"within_estimate":torque>=need}));
    }
    let drop = current * loop_ohms;
    Ok(
        json!({"axes":axes,"simultaneous_a":current,"input_w":5.*current,
        "drop_v":drop,"loop_loss_w":current*drop,"max_loop_mohm":150./current,
        "within_drop_budget":drop<=0.15,"within_current_budget":current<=limit}),
    )
}
