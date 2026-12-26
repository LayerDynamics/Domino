use std::{env, path::PathBuf, process::Command};
fn main() {
    let out = PathBuf::from(env::var("OUT_DIR").unwrap());
    for header in [
        "firmware/kinematics/head.hpp",
        "firmware/motion/head.hpp",
        "firmware/motion/head_limits.h",
    ] {
        println!("cargo:rerun-if-changed={header}");
    }
    for file in [
        "firmware/motion/head_limits.c",
        "firmware/motion/preview.cpp",
        "simulation/peripherals.c",
        "simulation/plant.cpp",
        "simulation/rv32.cpp",
    ] {
        println!("cargo:rerun-if-changed={file}");
        let mut compiler = Command::new(if file.ends_with("cpp") {
            "clang++"
        } else {
            "clang"
        });
        if env::var("HOST") != env::var("TARGET") {
            compiler.arg(format!("--target={}", env::var("TARGET").unwrap()));
        }
        let obj = out.join(format!("{}.o", file.split('/').last().unwrap()));
        assert!(compiler
            .args([
                "-O2",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-ffreestanding",
                "-fno-exceptions",
                "-c",
                file,
                "-o"
            ])
            .arg(&obj)
            .status()
            .unwrap()
            .success());
        let bin = if file.starts_with("firmware/") {
            "domino-desktop"
        } else {
            "domino-devices"
        };
        println!("cargo:rustc-link-arg-bin={bin}={}", obj.display());
    }
}
