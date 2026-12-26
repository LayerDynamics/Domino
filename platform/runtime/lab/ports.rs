use super::*;
extern "C" {
    fn capture_edges(
        data: *const u8,
        n: u32,
        ticks: *mut u32,
        high: *mut u32,
        cycles: *mut u32,
    ) -> i32;
    fn pwm_at_tick(hz: u32, duty: u32, tick: u64) -> u32;
}
#[derive(Clone, Default, Serialize)]
pub(super) struct Stream {
    message: String,
    period: u64,
    next: u64,
    dropped: u64,
    frames: std::collections::VecDeque<Value>,
}
impl Stream {
    pub(super) fn stop(&mut self) -> Value {
        self.period = 0;
        json!("Stream stopped")
    }
    pub(super) fn drain(&mut self) -> Value {
        let frames = std::mem::take(&mut self.frames);
        json!({"frames":frames,"dropped":self.dropped})
    }
}
impl Lab {
    pub(super) fn start_serial(&mut self, message: &str, baud: i64, period: u64) -> R<Value> {
        if self.serial.period != 0 || !self.serial.frames.is_empty() {
            return Err("Stop and drain previous session first".into());
        }
        let reply = self.exchange(message, baud)?;
        if reply["wire_us"].as_u64().unwrap() > period * 1000 {
            return Err("Frame exceeds sampling interval".into());
        }
        self.serial = Stream {
            message: message.to_owned(),
            period,
            next: self.now + period,
            ..Default::default()
        };
        Ok(json!("Sampling"))
    }
    pub(super) fn sample_serial(&mut self, now: u64) {
        let period = self.serial.period;
        if period == 0 || now < self.serial.next {
            return;
        }
        // Count missed deadlines instead of inventing historical sensor values.
        let missed = (now - self.serial.next) / period;
        self.serial.next += (missed + 1) * period;
        self.serial.dropped += missed;
        let sample = match self.exchange(&self.serial.message, 115200) {
            Ok(r) => json!({"ms":now,"rx":r["rx"],"wire_us":r["wire_us"]}),
            Err(e) => json!({"ms":now,"error":e}),
        };
        if self.serial.frames.len() == 16 {
            self.serial.frames.pop_front();
            self.serial.dropped += 1;
        }
        self.serial.frames.push_back(sample);
    }
    pub(super) fn terminal(&mut self, message: &str, baud: i64) -> R<Value> {
        let r = self.exchange(message, baud)?;
        if self.uart.len() >= 20 {
            self.uart.remove(0);
        }
        self.uart
            .push(format!("TX {message} · RX {}", r["rx"].as_str().unwrap()));
        Ok(r)
    }
    fn wire_level(&self, i: usize, tick: u64) -> u8 {
        if self.stuck[i] {
            return 0;
        }
        let Some(source) = self.links[i] else {
            return 0;
        };
        let pin = &self.pins[source];
        match pin.mode.as_str() {
            "pwm" => unsafe { pwm_at_tick(pin.hz, pin.duty, tick) as u8 },
            "output" => pin.value as u8,
            _ => 0,
        }
    }
    fn signal_time() -> u64 {
        SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap_or_default()
            .subsec_nanos() as u64
            / 10
    }
    pub(super) fn scope(&self, input: usize) -> R<Value> {
        let source = self.links[input].ok_or("Wire input to a PWM output first")?;
        let pin = &self.pins[source];
        if pin.mode != "pwm" {
            return Err("Source is not PWM".into());
        }
        let step = (100000000u64 / pin.hz as u64 / 1000).max(1);
        let start = Self::signal_time();
        let samples = (0..12000)
            .map(|i| self.wire_level(input, start + step * i))
            .collect::<Vec<_>>();
        let (mut ticks, mut high, mut cycles) = (0, 0, 0);
        let ok = unsafe {
            capture_edges(
                samples.as_ptr(),
                samples.len() as u32,
                &mut ticks,
                &mut high,
                &mut cycles,
            )
        };
        if ok == 0 {
            return Err("No periodic signal detected".into());
        }
        Ok(
            json!({"input":input,"source":source,"cycles":cycles,"measured_hz":cycles as f64*1e8/(ticks as f64*step as f64),"measured_duty":high as f64*100./ticks as f64}),
        )
    }

    pub(super) fn wire(&mut self) -> R<()> {
        for i in 0..16 {
            let Some(src) = self.links[i] else { continue };
            if src >= 16 || src == i || self.pins[i].mode != "input" {
                return Err("Disconnect input wire before changing mode".into());
            }
            let before = self.pins[i].value;
            self.pins[i].value = self.wire_level(i, Self::signal_time()) as i64;
            if before != self.pins[i].value {
                self.emit(&format!("pin{i}_{}", self.pins[i].value))
            }
        }
        Ok(())
    }
    fn exchange(&self, message: &str, baud: i64) -> R<Value> {
        if message.len() > 64 || !message.is_ascii() {
            return Err("Use up to 64 ASCII bytes".into());
        }
        if baud != 115200 {
            return Err("Framing error · peer requires 115200 8N1".into());
        }
        let reply = match message.trim().to_ascii_uppercase().as_str() {
            "ADC?" => format!("ADC {}", unsafe { adc(self.mv) }),
            "POSITION?" => format!("ENC {}", self.axis.feedback_ticks),
            "RPM?" if self.encoder_off => return Err("No encoder signal".into()),
            "RPM?" => format!("RPM {:.1}", self.rpm),
            "SCAN?" => self.devices.keys().cloned().collect::<Vec<_>>().join(","),
            "HELP" => "ADC? POSITION? RPM? SCAN?".into(),
            _ => return Err("Peer rejected command. Send HELP".into()),
        };
        let us = ((message.len() + reply.len() + 4) * 10_000_000).div_ceil(baud as usize);
        Ok(json!({"rx":reply,"wire_us":us}))
    }
    pub(super) fn current_ma(&self) -> i64 {
        if !self.power {
            0
        } else {
            85 + if self.yaw.enabled && self.yaw.jammed {
                500
            } else if self.yaw.enabled && (self.yaw.target - self.yaw.feedback()).abs() > 0.1 {
                180
            } else {
                0
            } + self.load_ma
                + self.duty.abs() * 4
                + if self.axis.jammed && self.axis.enabled {
                    500
                } else if self.axis.enabled && (self.axis.target - self.axis.feedback()).abs() > 0.1
                {
                    180
                } else {
                    0
                }
                + self.devices.len() as i64 * 3
                + self
                    .pins
                    .iter()
                    .filter(|p| p.mode == "output" && p.value == 1)
                    .count() as i64
                    * 5
        }
    }
    pub(super) fn rail(&self) -> Value {
        let current = self.current_ma();
        json!({"trip_ma":self.trip_ma,"external_ma":self.load_ma,"estimated_mA":current,"estimated_mV":if self.power{5000-current/10}else{0}})
    }
}
impl Lab {
    pub fn granted(&mut self, pin: usize, command: u8) -> R<u8> {
        if !self.power {
            return Err("Power off".into());
        }
        if !self.leases.values().any(|(_, p)| *p == pin) {
            return Err("No package lease".into());
        }
        match command {
            b'?' => (),
            b'0' | b'1' => {
                if self.links[pin].is_some()
                    || matches!(self.pins[pin].mode.as_str(), "pwm" | "input")
                {
                    return Err("Pin busy".into());
                }
                self.output(pin, (command - b'0') as i64);
                self.wire()?;
            }
            _ => return Err("Unknown pin operation".into()),
        }
        Ok(b'0' + self.pins[pin].value as u8)
    }
}
