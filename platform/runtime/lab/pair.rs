use super::*;
extern "C" {
    fn rv_run(
        rom: *const u32,
        len: u32,
        ram: *mut u32,
        r: *mut u32,
        pc: *mut u32,
        io: *mut u32,
        budget: u32,
    ) -> u32;
}
#[derive(Clone, Serialize, Deserialize, Default)]
pub(super) struct Cpu {
    flash: Vec<u32>,
    backup: Vec<u32>,
    boot: u64,
    held: bool,
    #[serde(skip)]
    registers: [u32; 32],
    #[serde(skip)]
    ram: Vec<u32>,
    #[serde(skip)]
    pc: u32,
    #[serde(skip)]
    io: [u32; 6],
    #[serde(skip)]
    fault: u32,
}
impl Cpu {
    fn clear_volatile(&mut self) {
        self.registers = [0; 32];
        self.registers[2] = 0xc00;
        self.ram = vec![0; 256];
        self.pc = 0;
        self.io = [0; 6];
        self.fault = 0;
    }
    fn reset(&mut self) {
        self.clear_volatile();
        if !self.held && !self.flash.is_empty() {
            self.boot = self.boot.wrapping_add(1)
        }
    }
    fn step(&mut self, peer: u32) {
        if self.held || self.flash.is_empty() || self.fault != 0 {
            return;
        }
        self.io[0] = self.io[0].wrapping_add(1);
        self.io[3] = peer;
        self.io[4] = self.boot as u32;
        // Guest memory is checked by the interpreter. No host pointer reaches firmware.
        assert_eq!(self.ram.len(), 256);
        self.fault = unsafe {
            rv_run(
                self.flash.as_ptr(),
                self.flash.len() as u32,
                self.ram.as_mut_ptr(),
                self.registers.as_mut_ptr(),
                &mut self.pc,
                self.io.as_mut_ptr(),
                64,
            )
        };
        if self.fault != 0 {
            self.io[2] = 0
        }
    }
    fn view(&self) -> Value {
        json!({"bytes":self.flash.len()*4,"backup_bytes":self.backup.len()*4,"boot":self.boot,"held":self.held,"ms":self.io[0],"counter":self.io[1],"gpio":self.io[2],"edges":self.io[5],"fault":self.fault,"pc":self.pc})
    }
}
impl Lab {
    pub(super) fn power_down_pair(&mut self) {
        for cpu in &mut self.pair {
            cpu.clear_volatile();
        }
    }
    pub fn boot_pair(&mut self) {
        if !self.power {
            return self.power_down_pair();
        }
        for c in &mut self.pair {
            c.reset()
        }
    }
    pub(super) fn advance_pair(&mut self, ms: u64) {
        for _ in 0..ms {
            let [a, b] = &mut self.pair;
            let previous = a.io[2];
            a.step(b.io[2]);
            b.step(previous);
        }
    }
    pub(super) fn pair_status(&self) -> Value {
        json!([self.pair[0].view(), self.pair[1].view()])
    }
    pub(super) fn program_cpu(&mut self, v: &Value) -> R<Value> {
        if !self.power {
            return Err("Virtual controllers are powered off".into());
        }
        let target = number(v, "target", 0, 1)? as usize;
        let c = &mut self.pair[target];
        match text(v, "action")? {
            "backup" if !c.flash.is_empty() => c.backup = c.flash.clone(),
            "download" => {
                return Ok(json!(c
                    .flash
                    .iter()
                    .flat_map(|w| w.to_le_bytes())
                    .collect::<Vec<_>>()))
            }
            "hold" => {
                c.held = true;
                c.reset()
            }
            "reset" => {
                c.held = false;
                c.reset()
            }
            "erase" => {
                c.flash.clear();
                c.held = true;
                c.reset()
            }
            "flash" | "restore" => {
                let rom = if v["action"] == "restore" {
                    c.backup.clone()
                } else {
                    let data: Vec<u8> =
                        serde_json::from_value(v["bytes"].clone()).map_err(|_| "Invalid image")?;
                    if data.len() % 4 != 0 || data.len() > 2048 {
                        return Err("Expected word-aligned raw RV32I up to 2048 bytes".into());
                    }
                    data.chunks_exact(4)
                        .map(|s| u32::from_le_bytes(s.try_into().unwrap()))
                        .collect()
                };
                if rom.is_empty() {
                    return Err("Empty image or missing backup".into());
                }
                let mut candidate = Cpu {
                    flash: rom,
                    boot: c.boot,
                    backup: c.backup.clone(),
                    ..Default::default()
                };
                candidate.reset();
                for _ in 0..10 {
                    candidate.step(0);
                    if candidate.fault != 0 {
                        return Err(format!(
                            "Invalid image, trap {} at PC {}",
                            candidate.fault, candidate.pc
                        ));
                    }
                }
                candidate.reset();
                candidate.boot = c.boot.wrapping_add(1);
                *c = candidate;
            }
            _ => return Err("Unknown command or missing image".into()),
        }
        Ok(c.view())
    }
}
