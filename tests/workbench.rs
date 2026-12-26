//! Local CLI and manager argument contract. A real board run is separate.
use std::{
    fs,
    io::Write,
    os::unix::fs::{symlink, PermissionsExt},
    path::PathBuf,
    process::{Command, Output, Stdio},
    sync::atomic::{AtomicUsize, Ordering},
};
struct Workspace(PathBuf);
impl Workspace {
    fn new() -> Self {
        static ID: AtomicUsize = AtomicUsize::new(0);
        let dir = std::env::temp_dir().join(format!(
            "domino-workbench-{}-{}",
            std::process::id(),
            ID.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&dir).unwrap();
        fs::create_dir(dir.join("domino")).unwrap();
        Self(dir)
    }
    fn exec(&self, args: &[&str], input: &[u8]) -> Output {
        let mut c = Command::new(env!("CARGO_BIN_EXE_domino-workbench"))
            .args(args)
            .env("HOME", &self.0)
            .env("DOMINO_WORKSPACE", self.0.join("projects"))
            .env("DOMINO_PROFILE", self.0.join("profile"))
            .env_remove("DOMINO_MODELS")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .unwrap();
        let _ = c.stdin.take().unwrap().write_all(input);
        c.wait_with_output().unwrap()
    }
    fn ok(&self, args: &[&str], input: &[u8]) -> String {
        let out = self.exec(args, input);
        assert!(
            out.status.success(),
            "{args:?}: {}",
            String::from_utf8_lossy(&out.stderr)
        );
        String::from_utf8(out.stdout).unwrap()
    }
}
impl Drop for Workspace {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
#[test]
fn workbench_persists_edits_and_rejects_invalid_projects() {
    let w = Workspace::new();
    let save = ["save", "sample.py"];
    let show = ["show", "sample.py"];
    w.ok(&save, b"import time\nprint(1)\n");
    w.ok(&["edit", "sample.py", "2", "print(2)"], b"");
    assert_eq!(w.ok(&show, b""), "import time\nprint(2)\n");
    assert_eq!(w.ok(&["files"], b""), "sample.py\n");
    assert_eq!(
        fs::metadata(w.0.join("projects/sample.py"))
            .unwrap()
            .permissions()
            .mode()
            & 0o777,
        0o600
    );
    for input in [vec![0], vec![], vec![b'x'; 32769], vec![255]] {
        assert!(!w.exec(&save, &input).status.success());
    }
    for args in [
        vec!["edit", "sample.py", "0", "x"],
        vec!["edit", "sample.py", "3", "x"],
        vec!["save", "../escape.py"],
        vec!["save", "test.py.sh"],
        vec!["start", "bad;name"],
        vec!["run", "sample.py", "ignored"],
    ] {
        assert!(!w.exec(&args, b"text").status.success());
    }
    symlink(w.0.join("projects/sample.py"), w.0.join("projects/link.py")).unwrap();
    assert!(!w.exec(&["save", "link.py"], b"changed").status.success());
    assert_eq!(w.ok(&show, b""), "import time\nprint(2)\n");
}
#[test]
fn workbench_checks_python_without_running_and_routes_companion() {
    let w = Workspace::new();
    w.ok(
        &["save", "check.py"],
        b"raise Exception('do not execute')\n",
    );
    assert!(w.ok(&["check", "check.py"], b"").contains("syntax OK"));
    w.ok(&["edit", "check.py", "1", "if ("], b"");
    assert!(!w.exec(&["check", "check.py"], b"").status.success());
    w.ok(
        &["companion", "remember", "-"],
        b"Desk plant is named Violet",
    );
    let response = w.ok(&["companion", "ask", "What is my desk plant called?"], b"");
    assert!(response.contains("\"answer\":\"Violet\""));
}
#[test]
fn workbench_only_starts_after_manager_acceptance() {
    let w = Workspace::new();
    let manager = w.0.join("domino/domino-app");
    fs::write(
        &manager,
        r#"#!/bin/sh
set -eu
printf '%s %s\n' "$1" "${2:-}" >> "$HOME/calls"
case "$1" in
    install|update)
        test "$3" = python
        test -s "$4"
        if test -f "$HOME/refuse"; then exit 9; fi
        cp "$4" "$HOME/submitted"
        ;;
esac
"#,
    )
    .unwrap();
    fs::set_permissions(&manager, fs::Permissions::from_mode(0o700)).unwrap();
    w.ok(&["save", "demo.py"], b"print(1)\n");
    w.ok(&["run", "demo.py"], b"");
    assert_eq!(fs::read(w.0.join("submitted")).unwrap(), b"print(1)\n");
    w.ok(&["edit", "demo.py", "1", "print(2)"], b"");
    w.ok(&["update", "demo.py"], b"");
    fs::write(w.0.join("refuse"), b"").unwrap();
    for op in ["update", "run"] {
        assert!(!w.exec(&[op, "demo.py"], b"").status.success());
    }
    w.ok(&["list"], b"");
    for op in ["logs", "stop", "remove"] {
        w.ok(&[op, "demo"], b"");
    }
    assert_eq!(fs::read(w.0.join("submitted")).unwrap(), b"print(2)\n");
    assert_eq!(fs::read_to_string(w.0.join("calls")).unwrap(),
        "install workbench-demo\nstart workbench-demo\nupdate workbench-demo\nupdate workbench-demo\ninstall workbench-demo\nlist \nlogs workbench-demo\nstop workbench-demo\nremove workbench-demo\n");
}
