use super::*;
#[derive(Serialize, Deserialize, Clone, Debug)]
pub enum Instruction {
    Pin(usize, i64),
    Toggle(usize),
    Servo(i64),
    Motor(i64),
    Log(String),
}
pub fn compile(source: &str) -> R<Vec<Instruction>> {
    let mut code = vec![];
    for line in source
        .split([';', '\n'])
        .map(str::trim)
        .filter(|s| !s.is_empty())
    {
        let fields = line.split_whitespace().collect::<Vec<_>>();
        let val = |s: &str, a, b| {
            s.parse::<i64>()
                .ok()
                .filter(|n| (a..=b).contains(n))
                .ok_or_else(|| format!("Out of range in {line}"))
        };
        code.push(match fields.as_slice() {
            ["pin", p, n] => Instruction::Pin(val(p, 0, 15)? as usize, val(n, 0, 1)?),
            ["toggle", p] => Instruction::Toggle(val(p, 0, 15)? as usize),
            ["servo", n] => Instruction::Servo(val(n, 0, 180)?),
            ["motor", n] => Instruction::Motor(val(n, -100, 100)?),
            ["log", _, ..] => Instruction::Log(line[4..].to_string()),
            _ => return Err(format!("Invalid instruction: {line}")),
        });
    }
    if code.is_empty() || code.len() > 16 {
        return Err("Use 1–16 instructions".into());
    }
    Ok(code)
}
#[derive(Serialize, Deserialize, Clone)]
pub struct Job {
    pub source: String,
    pub running: bool,
    pub interval: u64,
    pub due: u64,
    pub event: String,
    pub runs: u64,
    pub error: String,
}
impl Lab {
    pub fn execute(&mut self, source: &str) -> R<()> {
        if !self.power {
            return Err("Virtual power is off".into());
        }
        let code = compile(source)?;
        for i in &code {
            match i {
                Instruction::Servo(n) => self.limit(*n)?,
                Instruction::Motor(_) if self.encoder_off => return Err("No encoder signal".into()),
                Instruction::Pin(p, _) | Instruction::Toggle(p)
                    if self.links[*p].is_some() || self.pins[*p].mode == "pwm" =>
                {
                    return Err("Pin owned by PWM".into())
                }
                _ => (),
            }
        }
        for i in code {
            match i {
                Instruction::Pin(p, n) => self.output(p, n),
                Instruction::Toggle(p) => self.output(p, 1 - self.pins[p].value),
                Instruction::Servo(n) => self.move_to(n),
                Instruction::Motor(n) => self.duty = n,
                Instruction::Log(s) => self.log(&s),
            }
        }
        Ok(())
    }
    pub fn fire(&mut self, key: &str) {
        let Some(mut j) = self.jobs.remove(key) else {
            return;
        };
        if j.running {
            match self.execute(&j.source) {
                Ok(()) => {
                    j.runs += 1;
                    j.error.clear();
                    self.log(&format!("{key} #{}", j.runs))
                }
                Err(e) => {
                    j.error = e;
                    j.running = false;
                }
            }
            if j.event.is_empty() && j.interval == 0 {
                j.running = false
            }
            if j.interval > 0 {
                j.due += ((self.now.saturating_sub(j.due) / j.interval) + 1) * j.interval;
            }
        }
        self.jobs.insert(key.into(), j);
    }
    pub fn emit(&mut self, event: &str) {
        self.log(&format!("event {event}"));
        let keys = self
            .jobs
            .iter()
            .filter(|(_, j)| j.running && j.event == event)
            .map(|(k, _)| k.clone())
            .collect::<Vec<_>>();
        for k in keys {
            self.fire(&k)
        }
    }
}
fn resources(source: &str) -> R<Vec<usize>> {
    Ok(compile(source)?
        .into_iter()
        .filter_map(|i| match i {
            Instruction::Pin(p, _) | Instruction::Toggle(p) => Some(p),
            Instruction::Servo(_) => Some(16),
            Instruction::Motor(_) => Some(17),
            _ => None,
        })
        .collect())
}
impl Lab {
    pub(super) fn available(&self, p: usize, except: &str) -> R<()> {
        if p == 16 && self.gaze.active {
            return Err("Pitch reserved by gaze".into());
        }
        if let Some((owner, _)) = self.leases.values().find(|(_, pin)| *pin == p) {
            return Err(format!("Owned by {owner}"));
        }
        for (key, j) in &self.jobs {
            if j.running && key != except && resources(&j.source)?.contains(&p) {
                return Err(format!("Owned by {key}"));
            }
        }
        for (slot, source) in self.firmware.iter().enumerate() {
            if except != format!("slot{slot}") && resources(source)?.contains(&p) {
                return Err(format!("Owned by boot slot {slot}"));
            }
        }
        Ok(())
    }
    pub(super) fn check_program(&self, src: &str, key: &str) -> R<()> {
        for p in resources(src)? {
            self.available(p, key)?;
        }
        self.clone().execute(src)
    }
    pub(super) fn install_boot(&mut self, slot: usize, source: &str) -> R<()> {
        let key = format!("slot{slot}");
        self.check_program(source, &key)?;
        if resources(source)?.iter().any(|p| *p >= 16) {
            return Err("Boot programs cannot arm actuators".into());
        }
        for p in resources(&self.firmware[slot])? {
            if p < 16 {
                self.pins[p] = Pin::default();
            }
        }
        self.execute(source)?;
        self.firmware[slot] = source.into();
        Ok(())
    }
    pub(super) fn brake(&mut self) {
        self.duty = 0;
        for j in self.jobs.values_mut() {
            if resources(&j.source).unwrap_or_default().contains(&17) {
                j.running = false
            }
        }
    }
}
