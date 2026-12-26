#[path = "../../hardware-abstraction/axis.rs"]
mod axis;
mod gaze;
mod pair;
mod ports;
use axis::Joint;
#[path = "../../../simulation/servo.rs"]
mod servo;
use servo::Servo;
mod program;
use program::*;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::BTreeMap as Map;
use std::time::{SystemTime, UNIX_EPOCH};
type R<T> = Result<T, String>;
extern "C" {
    fn advance(rpm: *mut f64, counts: *mut f64, duty: i32, ms: u32);
    fn interpolate(start: f64, end: f64, t: f64) -> f64;
    fn adc(mv: u32) -> u32;
    fn pwm(hz: u32, duty: u32, us: u32) -> u32;
    fn centroid(p: *const u8, w: u32, h: u32, t: u32, x: *mut f64, y: *mut f64) -> u32;
}
pub fn clock() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64
}
#[path = "../../../companion/memory/notebook.rs"]
mod notebook;
#[derive(Serialize, Deserialize, Clone, Default)]
struct Pin {
    mode: String,
    value: i64,
    hz: u32,
    duty: u32,
}
#[derive(Serialize, Deserialize, Clone)]
struct Device {
    driver: String,
    enabled: bool,
    gain: i64,
    registers: Vec<u8>,
}
#[derive(Serialize, Deserialize, Clone)]
struct Path {
    start: u64,
    step: u64,
    points: Vec<i64>,
    #[serde(default)]
    yaw: Vec<i64>,
}
#[derive(Serialize, Deserialize, Clone)]
pub struct Lab {
    now: u64,
    #[serde(default)]
    leases: Map<String, (String, usize)>,
    power: bool,
    #[serde(default)]
    load_ma: i64,
    #[serde(default)]
    trip_ma: Option<i64>,
    link: bool,
    #[serde(default)]
    gaze: gaze::Gaze,
    #[serde(default)]
    pair: [pair::Cpu; 2],
    axis: Servo,
    #[serde(default)]
    yaw: Servo,
    limits: [i64; 2],
    motion: Option<Path>,
    duty: i64,
    rpm: f64,
    counts: f64,
    pins: [Pin; 16],
    mv: u32,
    devices: Map<String, Device>,
    drivers: Map<String, bool>,
    spi: Vec<u8>,
    uart: Vec<String>,
    #[serde(skip)]
    serial: ports::Stream,
    jobs: Map<String, Job>,
    events: Vec<String>,
    firmware: [String; 2],
    backup: [String; 2],
    compute: String,
    #[serde(flatten)]
    book: notebook::Book,
    expression: String,
    #[serde(default)]
    links: [Option<usize>; 16],
    #[serde(default)]
    stuck: [bool; 16],
    #[serde(default)]
    paths: Map<String, Path>,
    #[serde(default)]
    files: Map<String, String>,
    #[serde(default)]
    encoder_off: bool,
    #[serde(default)]
    history: Vec<u32>,
    #[serde(default)]
    home: i64,
}
fn number(v: &Value, k: &str, lo: i64, hi: i64) -> R<i64> {
    v[k].as_i64()
        .filter(|n| (lo..=hi).contains(n))
        .ok_or_else(|| format!("{k} must be an integer in {lo}..{hi}"))
}
fn text<'a>(v: &'a Value, k: &str) -> R<&'a str> {
    v[k].as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty() && s.len() <= 512)
        .ok_or_else(|| format!("Enter {k} (1–512 bytes)"))
}
fn name(v: &Value) -> R<String> {
    let n = text(v, "name")?;
    if n.len() > 32
        || !n
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"_-".contains(&b))
    {
        return Err("Use a short alphanumeric name".into());
    }
    Ok(n.into())
}
fn bytes(v: &Value) -> R<Vec<u8>> {
    text(v, "hex")?
        .split_whitespace()
        .map(|s| u8::from_str_radix(s, 16).map_err(|_| "Expected space-separated hex bytes".into()))
        .collect()
}
impl Device {
    fn new(driver: &str) -> Self {
        Self {
            driver: driver.into(),
            enabled: true,
            gain: 1,
            registers: vec![0; 256],
        }
    }
}
impl Lab {
    pub fn new() -> Self {
        let mut l = Self {
            now: clock(),
            leases: Map::new(),
            power: true,
            load_ma: 0,
            trip_ma: None,
            link: true,
            gaze: Default::default(),
            pair: Default::default(),
            axis: Servo::default(),
            yaw: Servo::default(),
            limits: [0, 180],
            motion: None,
            duty: 0,
            rpm: 0.,
            counts: 0.,
            pins: Default::default(),
            mv: 0,
            devices: Map::new(),
            drivers: Map::from([("register".into(), true), ("light".into(), true)]),
            spi: vec![255; 256],
            uart: vec![],
            serial: Default::default(),
            jobs: Map::new(),
            events: vec![],
            firmware: ["log service-ready".into(), "log user-ready".into()],
            backup: ["log service-ready".into(), "log user-ready".into()],
            compute: "cpu".into(),
            book: Default::default(),
            expression: "calm".into(),
            links: Default::default(),
            stuck: Default::default(),
            paths: Map::new(),
            files: Map::new(),
            encoder_off: false,
            history: vec![],
            home: 90,
        };
        l.devices.insert("16".into(), Device::new("light"));
        l
    }
    fn log(&mut self, s: &str) {
        if self.events.len() >= 100 {
            self.events.remove(0);
        }
        self.events.push(format!("{} {}", self.now, s))
    }
    fn limit(&self, n: i64) -> R<()> {
        if self.axis.stopped {
            return Err("Stopped. Reset first".into());
        }
        if self.axis.fault {
            return Err("Stall latched. Release jam then reset".into());
        }
        if n < self.limits[0] || n > self.limits[1] {
            return Err("Outside calibrated limits".into());
        }
        Ok(())
    }
    fn move_to(&mut self, n: i64) {
        self.axis.command(n as f64);
        self.yaw.inhibit();
        self.motion = None
    }
    fn output(&mut self, p: usize, n: i64) {
        self.pins[p] = Pin {
            mode: "output".into(),
            value: n,
            ..Pin::default()
        }
    }
    pub fn powered(&self) -> bool {
        self.power
    }
    pub fn safe_stop(&mut self) {
        self.abort_gaze();
        self.yaw.inhibit();
        self.motion = None;
        self.axis.inhibit();
        self.duty = 0;
        self.rpm = 0.;
        self.now = clock();
        for j in self.jobs.values_mut() {
            if j.source
                .split([';', '\n'])
                .any(|s| matches!(s.split_whitespace().next(), Some("servo" | "motor")))
            {
                j.running = false
            }
        }
    }
    fn shutdown(&mut self) {
        self.power = false;
        self.power_down_pair();
        self.serial = Default::default();
        self.safe_stop();
        self.links = Default::default();
        self.stuck = Default::default();
        self.pins = Default::default();
    }
    pub fn protect_supply(&mut self) -> bool {
        let draw = self.current_ma();
        if draw <= 1000 {
            return false;
        }
        self.shutdown();
        self.trip_ma = Some(draw);
        self.log(&format!(
            "Overload at {draw} mA. Disconnect extra load and reset."
        ));
        true
    }
    pub fn tick(&mut self, now: u64) -> bool {
        let elapsed = now.saturating_sub(self.now).min(2000);
        self.now = now;
        if !self.power {
            return self.gaze_tick();
        }
        self.advance_pair(elapsed);
        self.sample_serial(now);
        unsafe {
            advance(
                &mut self.rpm,
                &mut self.counts,
                self.duty as i32,
                elapsed as u32,
            )
        }
        let mut dirty = false;
        if let Some(m) = &self.motion {
            let dt = now.saturating_sub(m.start);
            let i = (dt / m.step) as usize;
            if !m.yaw.is_empty() {
                let y = if i + 1 >= m.yaw.len() {
                    *m.yaw.last().unwrap() as f64
                } else {
                    unsafe {
                        interpolate(
                            m.yaw[i] as f64,
                            m.yaw[i + 1] as f64,
                            (dt % m.step) as f64 / m.step as f64,
                        )
                    }
                };
                self.yaw.command(y);
            }
            if i + 1 >= m.points.len() {
                let last = *m.points.last().unwrap() as f64;
                self.axis.command(last);
                if (self.axis.feedback() - last).abs() < 0.05
                    && (self.yaw.feedback() - self.yaw.target).abs() < 0.05
                {
                    self.yaw.inhibit();
                    self.motion = None;
                    self.log("sequence settled");
                    dirty = true
                }
            } else {
                self.axis.command(unsafe {
                    interpolate(
                        m.points[i] as f64,
                        m.points[i + 1] as f64,
                        (dt % m.step) as f64 / m.step as f64,
                    )
                });
            }
        }
        if self.yaw.step(elapsed) {
            dirty = true;
            if self.yaw.fault {
                self.safe_stop();
                self.axis.fault = true;
                self.log("yaw stalled, both drives inhibited");
            }
        }
        if self.axis.step(elapsed) {
            dirty = true;
            if self.axis.fault {
                self.yaw.inhibit();
                self.motion = None;
                self.log("stall: drive inhibited")
            } else if self.motion.is_none() {
                self.log("target reached")
            }
        }
        dirty |= self.gaze_tick();
        let due = self
            .jobs
            .iter()
            .filter(|(_, j)| j.running && j.event.is_empty() && now >= j.due)
            .map(|(k, _)| k.clone())
            .collect::<Vec<_>>();
        for k in due {
            self.fire(&k);
            dirty = true
        }
        let _ = self.wire();
        self.protect_supply() || dirty
    }
    pub fn view(&self) -> Value {
        let mut view = json!(self);
        view["stream"] = json!(self.serial);
        view["pair"] = self.pair_status();
        view["rail"] = self.rail();
        view["angle"] = json!(self.axis.feedback());
        view["encoder"] = if self.encoder_off {
            Value::Null
        } else {
            json!(self.counts.round() as i64)
        };
        view["adc"] = json!(unsafe { adc(self.mv) });
        view["devices"] = json!(self
            .devices
            .iter()
            .map(|(k, d)| json!({"address":k,"driver":d.driver,"enabled":d.enabled,"gain":d.gain}))
            .collect::<Vec<_>>());
        view.as_object_mut().unwrap().remove("spi");
        view
    }
    pub fn apply(&mut self, v: &Value) -> R<Value> {
        let op = text(v, "op")?;
        let action = v["action"].as_str().unwrap_or("");
        let n = |k, a, b| number(v, k, a, b);
        let key = || n("address", 8, 119).map(|x| x.to_string());
        if op == "gaze" {
            return self.gaze_request(v);
        }
        if self.gaze.active
            && (op == "servo" && action == "reset" || op == "sequence" && action == "cancel")
        {
            self.abort_gaze()
        }
        if op == "lease" {
            let id = text(v, "id")?.to_owned();
            let pin = number(v, "pin", 0, 15)? as usize;
            let owner = text(v, "owner")?.to_owned();
            if action == "release" {
                if self.leases.get(&id) != Some(&(owner, pin)) {
                    return Err("Lease mismatch".into());
                }
                self.leases.remove(&id);
                if !self.leases.values().any(|(_, p)| *p == pin) {
                    self.pins[pin] = Pin::default();
                    self.wire()?;
                }
            } else if action == "reserve" {
                if self.leases.contains_key(&id) {
                    return Err("Duplicate lease".into());
                }
                if !self.leases.values().any(|(o, p)| o == &owner && *p == pin) {
                    self.available(pin, "")?;
                    if self.links[pin].is_some() || self.pins[pin].mode != Pin::default().mode {
                        return Err("Release pin first".into());
                    }
                }
                self.leases.insert(id, (owner, pin));
            } else {
                return Err("Invalid lease action".into());
            }
            return Ok(json!(true));
        }
        if !self.power && !matches!(op, "power" | "diagnostics" | "storage" | "read") {
            return Err("Turn virtual power on".into());
        }
        if !self.link && !matches!(op, "connect" | "read" | "power" | "diagnostics") {
            return Err("Reconnect the virtual link".into());
        }
        let mut result = json!(op);
        match op {
            "read" => (),
            "cpu" => return self.program_cpu(v),
            "servo" => {
                match action {
                    "jam" => {
                        self.axis.jammed = true;
                        return Ok(json!("obstruction applied"));
                    }
                    "release" => {
                        self.axis.jammed = false;
                        return Ok(json!("obstruction removed"));
                    }
                    "reset" => {
                        if self.axis.jammed || self.yaw.jammed {
                            return Err("Remove obstruction first".into());
                        }
                        self.axis.fault = false;
                        self.yaw.fault = false;
                        self.axis.stopped = false;
                        self.yaw.inhibit();
                        self.motion = None;
                        self.axis.inhibit();
                        return Ok(json!("drive disarmed"));
                    }
                    "stop" => {
                        self.safe_stop();
                        self.axis.stopped = true;
                        self.axis.inhibit();
                        self.yaw.inhibit();
                        self.motion = None;
                        return Ok(json!("stopped"));
                    }
                    _ => (),
                }
                self.available(16, "")?;
                self.axis.speed = n("speed", 1, 300)?;
                let a = n("angle", 0, 180)?;
                self.limit(a)?;
                self.move_to(a)
            }
            "motor" => {
                if action == "brake" {
                    self.brake()
                } else {
                    self.available(17, "")?;
                    if self.encoder_off {
                        return Err("No encoder signal".into());
                    }
                    self.duty = n("duty", -100, 100)?
                }
            }
            "encoder" => {
                if action == "disconnect" {
                    self.brake();
                    self.encoder_off = true;
                    return Ok(json!("lost feedback"));
                }
                if action == "reconnect" {
                    self.encoder_off = false
                }
                if self.encoder_off {
                    return Err("No encoder signal".into());
                }
                if action == "zero" {
                    self.counts = 0.
                }
                result = json!({"ticks":self.counts.round(),"rpm":self.rpm})
            }
            "calibrate" => {
                self.available(16, "")?;
                let lo = n("min", 0, 179)?;
                let hi = n("max", lo + 1, 180)?;
                let offset = n("offset", -45, 45)?;
                if lo + offset < 0
                    || hi + offset > 180
                    || self.axis.fault
                    || !(lo * 10..=hi * 10).contains(&(self.axis.feedback_ticks - 10 * offset))
                {
                    return Err(
                        "Range must contain shaft position and fit 0–180° after offset".into(),
                    );
                }
                self.axis.offset = offset;
                self.limits = [lo, hi];
                let home = n("home", lo, hi)?;
                self.limit(home)?;
                self.home = home;
                self.move_to(home)
            }
            "sequence" => {
                let k = name(v)?;
                if matches!(action, "jam-yaw" | "release-yaw") {
                    self.yaw.jammed = action == "jam-yaw";
                    return Ok(json!(self.yaw.jammed));
                }
                if action == "cancel" {
                    self.yaw.inhibit();
                    self.motion = None;
                    self.axis.inhibit();
                    return Ok(json!("cancelled"));
                }
                if action == "replay" {
                    let mut m = self.paths.get(&k).ok_or("Save a sequence first")?.clone();
                    m.start = self.now;
                    m.points[0] = self.axis.feedback().round() as i64;
                    for &a in &m.points {
                        self.limit(a)?
                    }
                    self.available(16, "")?;
                    let largest = m
                        .points
                        .windows(2)
                        .map(|pair| pair[1].abs_diff(pair[0]))
                        .max()
                        .unwrap_or(0);
                    m.step = m
                        .step
                        .max((largest * 1500).div_ceil(self.axis.speed as u64));
                    self.yaw.inhibit();
                    if !m.yaw.is_empty() {
                        if m.yaw.len() != m.points.len() {
                            return Err("Unequal axis lengths".into());
                        }
                        m.yaw[0] = self.yaw.feedback().round() as i64;
                        for pair in m.yaw.windows(2) {
                            m.step = m.step.max(
                                (pair[1].abs_diff(pair[0]) * 1500).div_ceil(self.yaw.speed as u64),
                            );
                        }
                    }
                    self.motion = Some(m);
                    return Ok(json!("playing"));
                }
                let mut points = vec![self.axis.feedback().round() as i64];
                let mut yaw = vec![self.yaw.feedback().round() as i64];
                for word in text(v, "points")?.split(',') {
                    let (word, y) = if let Some((pitch, y)) = word.split_once('/') {
                        let a = y.trim().parse::<i64>().map_err(|_| "Invalid yaw")?;
                        if !(0..=180).contains(&a) {
                            return Err("Yaw outside 0–180".into());
                        }
                        (pitch, Some(a))
                    } else {
                        (word, None)
                    };
                    if let Some(y) = y {
                        yaw.push(y)
                    }
                    let a = word
                        .trim()
                        .parse()
                        .map_err(|_| "Expected angles separated by commas")?;
                    self.limit(a)?;
                    points.push(a)
                }
                if yaw.len() == 1 {
                    yaw.clear()
                } else if yaw.len() != points.len() {
                    return Err("Specify yaw for every point".into());
                }
                self.paths.insert(
                    k,
                    Path {
                        points,
                        yaw,
                        start: self.now,
                        step: n("ms", 50, 60000)? as u64,
                    },
                );
            }
            "digital" | "pwm" => {
                let p = n("pin", 0, 15)? as usize;
                if op == "digital" && action == "capture" {
                    return self.scope(p);
                }
                if action != "read" {
                    self.available(p, "")?
                }
                if op == "digital" && matches!(action, "stuck-low" | "repair") {
                    if self.links[p].is_none() {
                        return Err("Connect an input first".into());
                    }
                    self.stuck[p] = action == "stuck-low";
                    self.wire()?;
                    return Ok(json!(self.pins[p]));
                }
                if self.links[p].is_some() && !matches!(action, "release" | "wire" | "read") {
                    return Err("Disconnect wire first".into());
                }
                if action == "release" {
                    self.links[p] = None;
                    self.stuck[p] = false;
                    self.pins[p] = Pin::default();
                    self.wire()?;
                    return Ok(json!("released"));
                }

                if action == "wire" {
                    let src = n("source", 0, 15)? as usize;
                    if matches!(self.pins[p].mode.as_str(), "output" | "pwm") {
                        return Err("Release destination pin first".into());
                    }
                    self.pins[p].mode = "input".into();
                    self.links[p] = Some(src);
                    self.wire()?;
                    result = json!(self.pins[p])
                } else if op == "pwm" {
                    if self.pins[p].mode == "output" {
                        return Err("Release digital output first".into());
                    }
                    let hz = n("hz", 1, 100000)? as u32;
                    let duty = n("duty", 0, 100)? as u32;
                    self.pins[p] = Pin {
                        mode: "pwm".into(),
                        hz,
                        duty,
                        value: 0,
                    };
                    result = json!({"period_us":1e6/hz as f64,"high_us":1e4*duty as f64/hz as f64,"samples":(0..40).map(|i|unsafe{pwm(hz,duty,i*50000/hz)}).collect::<Vec<_>>()});
                } else {
                    match action {
                        "release" => {
                            self.links[p] = None;
                            self.stuck[p] = false;
                            self.pins[p] = Pin::default()
                        }
                        "read" => (),
                        "input" | "output" => {
                            let value = n("value", 0, 1)?;
                            if self.pins[p].mode == "pwm" {
                                return Err("Release PWM first".into());
                            }
                            self.pins[p] = Pin {
                                mode: action.into(),
                                value,
                                ..Pin::default()
                            };
                            if action == "input" {
                                self.emit(&format!("pin{p}_{value}"))
                            }
                        }
                        _ => return Err("Unknown pin mode".into()),
                    }
                    result = json!(self.pins[p]);
                }
            }
            "analog" => {
                self.mv = n("mv", 0, 3300)? as u32;
                if self.history.len() >= 64 {
                    self.history.remove(0);
                }
                self.history.push(unsafe { adc(self.mv) });
                self.emit(if self.mv >= 1650 { "high" } else { "low" });
                result = json!({"counts":unsafe{adc(self.mv)},"mv":self.mv})
            }
            "devices" => {
                let k = key()?;
                match action {
                    "attach" => {
                        let driver = text(v, "driver")?;
                        if !self.drivers.contains_key(driver) || self.devices.contains_key(&k) {
                            return Err("Driver missing or address occupied".into());
                        }
                        self.devices.insert(k, Device::new(driver));
                    }
                    "detach" => {
                        self.devices.remove(&k).ok_or("Unknown address")?;
                    }
                    "scan" => result = json!(self.devices.keys().collect::<Vec<_>>()),
                    _ => return Err("Unknown operation".into()),
                }
            }
            "driver" => {
                let d = text(v, "driver")?;
                if !matches!(d, "light" | "register") {
                    return Err("Unknown driver".into());
                }
                match action {
                    "install" => {
                        self.drivers.insert(d.into(), true);
                    }
                    "remove" => {
                        if self.devices.values().any(|x| x.driver == d) {
                            return Err("Detach devices first".into());
                        }
                        self.drivers.remove(d);
                    }
                    _ => return Err("Invalid action".into()),
                }
            }
            "config" => {
                let d = self.devices.get_mut(&key()?).ok_or("Unknown address")?;
                d.gain = n("gain", 1, 8)?;
                d.enabled = action == "enable"
            }
            "i2c" | "spi" => {
                let r = n("register", 0, 255)? as usize;
                let regs = if op == "i2c" {
                    let d = self.devices.get_mut(&key()?).ok_or("No acknowledgement")?;
                    if !d.enabled {
                        return Err("Device disabled".into());
                    }
                    if d.driver == "light" {
                        if action == "write" && r <= 5 {
                            return Err("Sensor input is read-only".into());
                        }
                        d.registers[4..6]
                            .copy_from_slice(&((self.mv as i64 * d.gain) as u16).to_le_bytes());
                    }
                    &mut d.registers
                } else {
                    if n("mode", 0, 3)? != 0 || n("cs", 0, 15)? != 0 {
                        return Err("EEPROM requires mode 0, CS 0".into());
                    }
                    &mut self.spi
                };
                let len = match action {
                    "write" => {
                        let data = bytes(v)?;
                        let dst = regs.get_mut(r..r + data.len()).ok_or("Address overflow")?;
                        dst.copy_from_slice(&data);
                        data.len()
                    }
                    "read" => n("count", 1, 64)? as usize,
                    _ => return Err("Select read or write".into()),
                };
                result = json!(regs
                    .get(r..r + len)
                    .ok_or("Address overflow")?
                    .iter()
                    .map(|x| format!("{x:02X}"))
                    .collect::<Vec<_>>()
                    .join(" "));
            }
            "uart" => {
                let message = text(v, "message")?;
                let baud = n("baud", 300, 3000000)?;
                result = match action {
                    "stream" => {
                        self.start_serial(message, baud, n("period_ms", 20, 5000)? as u64)?
                    }
                    "stop" => self.serial.stop(),
                    "drain" => self.serial.drain(),
                    "send" | "" => self.terminal(message, baud)?,
                    _ => return Err("Unknown UART action".into()),
                };
            }
            "restore-files" => {
                if v["archive"]["format"] != 1 {
                    return Err("Unknown backup format".into());
                }
                let files: Map<String, String> =
                    serde_json::from_value(v["archive"]["files"].clone())
                        .map_err(|_| "Invalid files")?;
                if files.len() > 64 {
                    return Err("Too many files".into());
                }
                for (k, src) in &files {
                    name(&json!({"name":k}))?;
                    text(&json!({"source":src}), "source")?;
                    compile(src)?;
                }
                result = json!(files.len());
                self.files = files
            }
            "file" => {
                let k = name(v)?;
                match action {
                    "save" => {
                        if self.files.len() >= 64 && !self.files.contains_key(&k) {
                            return Err("File count limit".into());
                        }
                        let src = text(v, "source")?;
                        compile(src)?;
                        self.files.insert(k, src.into());
                    }
                    "open" => result = json!(self.files.get(&k).ok_or("File missing")?),
                    "delete" => {
                        self.files.remove(&k).ok_or("File missing")?;
                    }
                    _ => return Err("Unknown operation".into()),
                }
            }
            "event" => self.emit(&name(v)?),
            "rule" | "timer" | "schedule" | "app" => {
                let k = format!("{op}/{}", name(v)?);
                match action {
                    "remove" => {
                        self.jobs.remove(&k).ok_or("Unknown job")?;
                    }
                    "start" | "stop" => {
                        if action == "start" {
                            let j = self.jobs.get(&k).ok_or("Unknown job")?;
                            if op == "schedule" && (j.runs > 0 || j.due <= self.now) {
                                return Err("Schedule a new future time".into());
                            }
                            self.check_program(&j.source, &k)?
                        }
                        let j = self.jobs.get_mut(&k).ok_or("Unknown job")?;
                        j.running = action == "start";
                        if op != "schedule" {
                            j.due = self.now + j.interval;
                        }
                        j.error.clear()
                    }
                    "install" | "save" | "update" => {
                        let source = text(v, "source")?.to_owned();
                        compile(&source)?;
                        self.check_program(&source, &k)?;
                        let existing = self.jobs.get(&k);
                        if action == "install" && existing.is_some() {
                            return Err("Already installed".into());
                        }
                        if action == "update" && existing.is_none() {
                            return Err("Install first".into());
                        }
                        if existing.is_none() && self.jobs.len() >= 64 {
                            return Err("Job limit reached".into());
                        }
                        let interval = if matches!(op, "app" | "timer") {
                            n("ms", 200, 86400000)? as u64
                        } else {
                            0
                        };
                        let due = if op == "schedule" {
                            n("at", self.now as i64 + 1, 4102444800000)? as u64
                        } else {
                            self.now + interval
                        };
                        let event = if op == "rule" {
                            text(v, "event")?.to_string()
                        } else {
                            String::new()
                        };
                        let running = op != "app" || existing.is_some_and(|j| j.running);
                        let runs = if op == "schedule" {
                            0
                        } else {
                            existing.map_or(0, |j| j.runs)
                        };
                        self.jobs.insert(
                            k,
                            Job {
                                source,
                                running,
                                interval,
                                due,
                                event,
                                runs,
                                error: String::new(),
                            },
                        );
                    }
                    _ => return Err("Unknown job action".into()),
                }
            }
            "script" => {
                let src = text(v, "source")?;
                self.check_program(src, "")?;
                self.execute(src)?
            }
            "compile" => result = json!(compile(text(v, "source")?)?),
            "power" => match action {
                "load" => self.load_ma = number(v, "load_ma", 0, 3000)?,
                "reset" if self.load_ma == 0 => self.trip_ma = None,
                "reset" => return Err("Remove external load first".into()),
                "off" => self.shutdown(),
                "on" if self.trip_ma.is_some() => {
                    return Err("Overload latched. Remove load and reset first".into())
                }
                "on" if !self.power => {
                    self.power = true;
                    self.boot_pair();
                    for src in self.firmware.clone() {
                        if !compile(&src)?
                            .iter()
                            .any(|i| matches!(i, Instruction::Motor(_) | Instruction::Servo(_)))
                        {
                            self.execute(&src)?
                        }
                    }
                }
                "on" => {}
                _ => return Err("Unknown supply action".into()),
            },
            "connect" => self.link = action == "connect",
            "firmware" => {
                let slot = n("target", 0, 1)? as usize;
                match action {
                    "backup" => self.backup[slot] = self.firmware[slot].clone(),
                    "flash" | "restore" => {
                        let src = if action == "restore" {
                            self.backup[slot].clone()
                        } else {
                            text(v, "source")?.to_string()
                        };
                        self.install_boot(slot, &src)?;
                    }
                    _ => return Err("Unknown firmware action".into()),
                }
                result = json!(self.firmware[slot])
            }
            "storage" => {
                result = json!({"serialized_bytes":serde_json::to_vec(self).unwrap().len(),"jobs":self.jobs.len(),"notes":self.book.len(),"events":self.events.len()})
            }
            "diagnostics" => {
                result = json!({"trip_ma":self.trip_ma,"clock_ms":self.now,"powered":self.power,"connected":self.link,"failed_jobs":self.jobs.iter().filter(|(_,j)|!j.error.is_empty()).map(|(k,_)|k).collect::<Vec<_>>(),"limits_ok":self.limit(self.axis.feedback().round() as i64).is_ok()})
            }
            "compute" => {
                self.compute = match action {
                    "cpu" | "compact" => action.into(),
                    _ => return Err("Invalid compute profile".into()),
                }
            }
            "memory" => result = self.book.perform(v)?,
            "vision" => {
                let w = n("width", 1, 128)? as u32;
                let h = n("height", 1, 128)? as u32;
                let t = n("threshold", 1, 255)? as u32;
                let pixels = v["pixels"]
                    .as_array()
                    .ok_or("Missing frame")?
                    .iter()
                    .map(|p| {
                        p.as_u64()
                            .and_then(|n| u8::try_from(n).ok())
                            .ok_or("Bad pixel")
                    })
                    .collect::<Result<Vec<_>, _>>()?;
                if pixels.len() != (w * h) as usize {
                    return Err("Frame dimensions mismatch".into());
                }
                let (mut x, mut y) = (0., 0.);
                let count = unsafe { centroid(pixels.as_ptr(), w, h, t, &mut x, &mut y) };
                result = json!({"bright_pixels":count,"center":if count>0{Some([x,y])}else{None}});
                if count > 0 {
                    self.emit("light")
                }
            }
            _ => return Err("Unknown tool".into()),
        }
        if op != "read" {
            self.log(op)
        }
        self.wire()?;
        Ok(result)
    }
}
