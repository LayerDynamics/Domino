use std::path::Path;
#[test]
fn production_tree() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    for group in [
 "platform core runtime services communication application-manager hardware-abstraction",
 "companion personality memory cognition behavior perception expression inference",
 "firmware domino-rt motion kinematics drivers bootloader hal boards/uno-q boards/esp32 boards/rp2350 boards/domino-control",
 "system init supervisor device-manager package-manager kernel",
 "desktop backend frontend","sdk c cpp rust python","applications native scripts examples",
 ". simulation electronics mechanical tools tests docs"
 ]{
 let mut parts=group.split_whitespace();
 let base=root.join(parts.next().unwrap());
 for name in parts{
 let dir=base.join(name);
 assert!(dir.read_dir().unwrap().any(|e|e.unwrap().path().is_file()),"empty {}",dir.display());
 }
 }
}
#[test]
fn menu_has_all_product_areas() {
    let menu = include_str!("../desktop/frontend/navigation.js");
    for key in [
        "Companion",
        "Robotics",
        "GPIO",
        "Automation",
        "Modules",
        "Applications",
        "Intelligence",
        "System",
    ] {
        assert!(menu.contains(&format!("{key}:[")), "missing {key}");
    }
}
