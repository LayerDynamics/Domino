// Static screening using OpenCascade centroids. Distances mm, masses g.
use std::env;
fn positive(s: &str) -> Result<f64, String> {
    s.parse::<f64>()
        .ok()
        .filter(|v| v.is_finite() && *v > 0. && *v <= 10000.)
        .ok_or_else(|| format!("invalid input {s}"))
}
fn main() -> Result<(), String> {
    let a = env::args()
        .skip(1)
        .map(|s| positive(&s))
        .collect::<Result<Vec<_>, _>>()?;
    let [density, lcd, torque, amps, rail, mohm] = a[..] else {
        return Err(
            "pass printed_g_per_cc display_g tilt_Nm per_axis_A rail_A loop_milliohms".into(),
        );
    };
    let mut moment = [0.; 3];
    let mut total = 0.;
    let mut upper = 0.;
    let mut names = vec![];
    for row in include_str!("../mechanical/r5-load.csv").lines().skip(1) {
        let mut v = row.split(',');
        let part = v.next().unwrap();
        names.push(part);
        let data = v.map(|s| s.parse::<f64>().unwrap()).collect::<Vec<_>>();
        let [cc, x, y, z] = data[..] else {
            return Err("invalid CAD row".into());
        };
        if !data.iter().all(|x| x.is_finite()) || (part != "Display" && cc <= 0.) {
            return Err("invalid centroid".into());
        }
        let mass = match part {
            "Display" => lcd,
            "Dowel" => cc * 7.85,
            _ => cc * density,
        };
        total += mass;
        if matches!(part, "Head" | "SocketCap" | "CartridgeBezel" | "Display") {
            upper += mass;
            for (m, c) in moment.iter_mut().zip([x, y, z]) {
                *m += mass * c;
            }
        }
    }
    if names
        != [
            "Head",
            "CartridgeBezel",
            "SocketCap",
            "Slide",
            "Stud",
            "Dowel",
            "Display",
        ]
    {
        return Err("check CAD revision".into());
    }
    let [x, y, z] = moment.map(|m| m / upper);
    let offset = x.hypot(y) + z.abs() * 10f64.to_radians().sin();
    let required = 2. * 9.81 * upper * offset / 1e6;
    let peak = amps * 4.;
    let drop_mv = peak * mohm;
    println!("moving {total:.2} g, pivot payload {upper:.2} g, COM [{x:.2},{y:.2},{z:.2}] mm");
    println!(
        "2x gravity lift {:.3} N, conservative 2x tilt {:.4} Nm, torque margin {:.4} Nm",
        2. * total * 0.00981,
        required,
        torque - required
    );
    println!("4-axis 5V stress case {peak:.2} A, {drop_mv:.1} mV drop, {:.2} W loop loss, max loop {:.2} mOhm",peak*drop_mv/1000.,150./peak);
    if torque < required || rail < peak || drop_mv > 150. {
        std::process::exit(2)
    }
    Ok(())
}
