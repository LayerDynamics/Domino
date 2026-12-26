// Fixed, read-only kernel inventory. Never opens bus devices or probes addresses.
use super::*;
const READ: &str = r#"
test "$(hostname)" = domino || exit 1
tr -d '\000' </proc/device-tree/model; printf '\000'
for d in /sys/class/drm/*/status /sys/class/net/wlan*/operstate; do
 [ -r "$d" ] || continue
 p=${d%/*}; printf 'link\000%s\000%s\000' "${p##*/}" "$(cat "$d")"
done
for d in /dev/i2c-* /dev/spidev* /dev/ttyACM* /dev/ttyUSB*; do
 [ -c "$d" ] || continue
 a=restricted; if [ -r "$d" ] && [ -w "$d" ]; then a=read-write; elif [ -r "$d" ]; then a=read-only; fi
 printf 'port\000%s\000%s\000' "$d" "$a"
done
for d in /sys/bus/i2c/devices/[0-9]*-* /sys/bus/spi/devices/spi*; do
 [ -d "$d" ] || continue
 name=$(cat "$d/name" 2>/dev/null || cat "$d/modalias" 2>/dev/null)
 driver=$(readlink "$d/driver" || echo unbound)
 printf 'binding\000%s\000%s\000%s\000' "${d##*/}" "$name" "${driver##*/}"
done
for d in /sys/class/video4linux/*/name /sys/class/sound/card*/id /sys/class/input/event*/device/name; do
 [ -r "$d" ] || continue
 p=${d%/*}; p=${p%/device}; printf 'endpoint\000%s\000%s\000' "${p##*/}" "$(cat "$d")"
done
for d in /sys/bus/usb/devices/*; do
 [ -r "$d/idVendor" ] && [ -r "$d/idProduct" ] || continue
 printf 'usb\000%s\000%s:%s\000' "${d##*/}" "$(cat "$d/idVendor")" "$(cat "$d/idProduct")"
done
printf 'complete\000'
"#;
pub fn read() -> Option<Value> {
    let output = process::run(
        crate::process::adb().ok()?.args(["shell", "-T", READ]),
        vec![],
        7,
    )
    .ok()?;
    if !output.status.success() {
        return None;
    }
    parse(&String::from_utf8_lossy(&output.stdout))
}
fn parse(raw: &str) -> Option<Value> {
    let mut rows = raw.strip_suffix("\0complete\0")?.split('\0');
    if rows.next()? != "Arduino UnoQ" {
        return None;
    }
    let mut list = Vec::new();
    let clean = |s: &str| {
        if s.trim().is_empty() {
            "unavailable".to_string()
        } else {
            s.split_whitespace().collect::<Vec<_>>().join(" ")
        }
    };
    while let Some(field) = rows.next() {
        let id = rows.next()?;
        if id.is_empty() {
            return None;
        }
        let value = clean(rows.next()?);
        let (kind, detail) = match field {
            "link" => ("Link", value),
            "port" => ("Device node", value),
            "binding" => {
                let driver = clean(rows.next()?);
                if value == "dummy" {
                    ("Reserved address", value)
                } else {
                    ("Kernel client", format!("{value} · {driver}"))
                }
            }
            "usb" => ("USB vendor/product", value),
            "endpoint" => ("Endpoint", value),
            _ => return None,
        };
        list.push(json!([kind, id, detail]));
    }
    Some(json!({"model":"Arduino UnoQ","rows":list}))
}
#[test]
fn inventory_rejects_partial_or_wrong_target() {
    assert!(parse("Other\0complete\0").is_none());
    assert!(parse("Arduino UnoQ\0port\0/dev/i2c-1\0read-write").is_none());
    assert!(parse("Arduino UnoQ\0binding\0foo\0complete\0").is_none());
    let v=parse("Arduino UnoQ\0binding\x001-002a\0dummy\0dummy\0endpoint\0event1\0A|B\nC\0link\0wlan0\0\0complete\0").unwrap();
    assert_eq!(v["rows"][0][0], "Reserved address");
    assert_eq!(v["rows"][1][2], "A|B C");
    assert_eq!(v["rows"][2][2], "unavailable");
}
