"""Single managed FreeCAD window for saved P4 geometry, guarded KiCad opener.

Reinvoke after a batch. pcb3d (default) shows the last saved HeadAKeyed PCB via KiCad STEP export.
The editable pcb window is never closed automatically since its dirty state
cannot safely be inferred from KiCad's file lock.
"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "mechanical/domino-p4-electronics.FCStd"
PCB = ROOT / "electronics/DominoP4/Head/OptionA/HeadAKeyed.kicad_pcb"


def view_source(mode):
    return {"cad": MODEL, "pcb": PCB, "pcb3d": PCB, "keyed": PCB}[mode]


KICAD = Path(os.getenv("KICAD_CONTENTS", "/Applications/KiCad/KiCad.app/Contents"))
EDITOR = KICAD / "Applications/pcbnew.app/Contents/MacOS/pcbnew"
FC = Path(os.getenv("FREECAD_BIN_DIR", "/Applications/FreeCAD-26.3RC1.app/Contents/Resources/bin"))
STATE = Path(os.getenv("P4_RUNS", Path(os.environ.get("DOMINO_HOME", Path.home() / ".domino")).expanduser().resolve() / 'p4')).expanduser().resolve()/"viewer"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def put(path, record):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record))
    tmp.replace(path)


def export_board(folder, revision, mode="pcb3d"):
    board = view_source(mode)
    target = folder / "HeadAKeyed.step"
    with (folder/"export.log").open("xb") as log:
        subprocess.run([KICAD/"MacOS/kicad-cli", "pcb", "export", "step", "--subst-models",
                        "-o", target, board], stdout=log, stderr=subprocess.STDOUT, check=True)
    data = target.read_bytes()
    if (sha(board) != revision or not data.startswith(b"ISO-10303-21;")
            or b"END-ISO-10303-21;" not in data or b"MANIFOLD_SOLID_BREP" not in data):
        raise ValueError(f"Changed board or incomplete STEP. Inspect {folder}/export.log")
    print("Saved PCB snapshot", target, revision, flush=True)
    return target


def processes(name):
    result = subprocess.run(["/usr/bin/pgrep", "-ix", name], capture_output=True, text=True)
    if result.returncode not in (0, 1):
        raise ValueError("Cannot establish viewer ownership")
    return [int(s) for s in result.stdout.split()]


def pcb_locked():
    return os.path.lexists(PCB.with_name("~"+PCB.name+".lck"))


def editor(root, revision):
    if pcb_locked() or processes("pcbnew"):
        raise ValueError("Existing PCB editor or lock. Save and close it before reloading, or use pcb3d for the saved file.")
    with (root/"pcbnew.log").open("ab") as log:
        proc = subprocess.Popen([EDITOR, PCB], stdout=log, stderr=subprocess.STDOUT,
                                start_new_session=True)
    for _ in range(150):
        if proc.poll() is not None:
            break
        if pcb_locked() and processes("pcbnew") == [proc.pid] and sha(PCB) == revision:
            print("KiCad opened and locked", PCB, revision)
            return
        time.sleep(.1)
    raise ValueError("PCB editor launch unconfirmed. Check pcbnew.log and existing windows.")


def safe_to_replace(app, gui, owned, path):
    docs = list(app.listDocuments().values())
    if owned is None:
        return not docs
    if len(docs)!=1 or docs[0] is not owned or app.ActiveDocument is not owned:
        return False
    view = gui.activeDocument()
    return (Path(owned.FileName).resolve() == path and view is not None
            and view.Modified is False and not view.getInEdit() and not gui.Control.activeDialog())


def listen(root):
    """Executed inside the dedicated FreeCAD process on the Qt main thread."""
    import FreeCAD as app
    import FreeCADGui as gui
    from PySide import QtCore

    current = None
    opened = None
    loaded_hash = None
    key = None
    last = None
    def tick():
        nonlocal current, opened, key, last, loaded_hash
        req = json.loads((root/"request.json").read_text())
        if last == req["id"]:
            return
        last = req["id"]
        response = dict(id=last, pid=os.getpid())
        try:
            if time.time() > req["expires"]:
                raise ValueError("Expired refresh request")
            source = view_source(req["mode"])
            new_key = (req["mode"], req["revision"], req["sha"])
            if not safe_to_replace(app,gui,current,opened):
                raise ValueError("Foreign or modified document, modal dialog or editing in progress")
            target = Path(req["target"]).resolve()
            if req["mode"] == "cad":
                valid = target == MODEL
            else:
                valid = (req["mode"] in ("pcb3d","keyed") and
                         target.is_relative_to(root) and target.name == "HeadAKeyed.FCStd")
            if not valid:
                raise ValueError("Unexpected preview path")
            if sha(source)!=new_key[1] or sha(target)!=req["sha"]:
                raise ValueError("Revision changed before refresh")
            if current is not None and opened != MODEL and sha(opened) != loaded_hash:
                raise ValueError("Preview changed independently. Leave open for inspection.")
            if key != new_key or current is None:
                if current is not None:
                    app.closeDocument(current.Name)
                    current = None
                if app.listDocuments():
                    raise ValueError("A document remains open")
                current = app.openDocument(str(target))
                opened = target
                loaded_hash = req["sha"]
                key = new_key
            if (current is None or not current.Objects or not safe_to_replace(app,gui,current,opened)
                    or sha(source)!=key[1] or sha(opened)!=loaded_hash):
                raise ValueError("Native document readback failed")
            win = gui.getMainWindow()
            win.raise_()
            win.activateWindow()
            response.update(revision=key[1], target=str(opened))
        except Exception as exc:
            response["error"] = str(exc)
        put(root/"reply.json",response)

    timer = QtCore.QTimer(gui.getMainWindow())
    timer.timeout.connect(tick)
    timer.start(350)
    gui.getMainWindow().p4Timer = timer


def session():
    """A PID selects the candidate listener. Only a matching live reply confirms it."""
    pids = processes("freecad")
    for file in (STATE/"owner.json", STATE/"reply.json"):
        if file.exists():
            candidate = json.loads(file.read_text())["pid"]
            if candidate in pids:
                return candidate, [p for p in pids if p != candidate]
    return None, pids


def preview(mode, folder, revision, target):
    pid, foreign = session()
    reply = STATE/"reply.json"
    if foreign and mode == "cad":
        raise ValueError(f"Unmanaged FreeCAD processes {foreign}. Check the existing assembly before opening another.")
    if foreign:
        print("Leaving unmanaged FreeCAD processes untouched", foreign, flush=True)
    token = uuid.uuid4().hex
    put(STATE/"request.json", dict(id=token,mode=mode,target=str(target),expires=time.time()+60,
                                   revision=revision,sha=sha(target)))
    proc = None
    if pid is None:
        macro = folder/"preview.FCMacro"
        macro.write_text(f"import runpy,pathlib\nrunpy.run_path({str(Path(__file__).resolve())!r})['listen'](pathlib.Path({str(STATE)!r}))\n")
        home = folder/"home"
        home.mkdir()
        with (folder/"viewer.log").open("xb") as log:
            proc = subprocess.Popen([FC/"freecad",macro],stdout=log,stderr=subprocess.STDOUT,
                                    env=dict(os.environ,FREECAD_USER_HOME=str(home)),
                                    start_new_session=True)
        pid = proc.pid
        put(STATE/"owner.json", dict(pid=pid, macro=str(macro)))
    for _ in range(600):
        if proc and proc.poll() is not None:
            break
        if reply.exists():
            result = json.loads(reply.read_text())
            if result["id"] == token and result["pid"] == pid:
                if "error" in result:
                    raise ValueError(result["error"])
                print("FreeCAD readback",pid,result["target"],result["revision"])
                return
        time.sleep(.1)
    raise ValueError(f"No FreeCAD readback for {token}. Inspect {folder}.")


def convert(folder, step):
    macro = folder/"import.FCMacro"
    target = folder/(step.stem+".FCStd")
    macro.write_text(f"""import FreeCAD,Part,os
d=FreeCAD.newDocument()
s=Part.read({str(step)!r})
if s.isNull() or not s.Solids:
    os._exit(1)
d.addObject('Part::Feature','{step.stem}').Shape=s
d.recompute()
d.saveAs({str(target)!r})
FreeCAD.closeDocument(d.Name)
d=FreeCAD.openDocument({str(target)!r})
print('Reopened solids',len(d.{step.stem}.Shape.Solids),flush=True)
os._exit(int(not d.{step.stem}.Shape.Solids))
""")
    log = folder/"import.log"
    with log.open("xb") as stream:
        subprocess.run([FC/"freecadcmd", macro],stdout=stream,stderr=subprocess.STDOUT,check=True)
    if "Reopened solids" not in log.read_text() or not target.is_file():
        raise ValueError(f"Missing solid readback in {log}")
    return target


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",nargs="?",default="pcb3d",choices=["pcb","cad","pcb3d","keyed"])
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--status", action="store_true")
    group.add_argument("--export-only", action="store_true")
    args = parser.parse_args(argv)
    if args.export_only and args.mode not in ("pcb3d","keyed"):
        parser.error("--export-only requires pcb3d or keyed")
    try:
        source = view_source(args.mode)
        revision = sha(source)
        if args.status:
            print("On disk", source, revision)
            if args.mode=="pcb":
                print("PCB lock",pcb_locked(),"editor processes",processes("pcbnew"))
            else:
                pid, foreign = session()
                print("Managed FreeCAD candidate",pid,"unmanaged processes",foreign)
                reply = STATE/"reply.json"
                if reply.exists():
                    print("Last response only",reply.read_text())
            return 0
        if STATE.is_relative_to(ROOT):
            raise ValueError("Viewer artifacts belong outside checkout")
        STATE.mkdir(mode=0o700,parents=True,exist_ok=True)
        with (STATE/"manager.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if args.mode=="pcb":
                editor(STATE,revision)
                return 0
            folder=Path(tempfile.mkdtemp(dir=STATE))
            if args.mode in ("pcb3d","keyed"):
                source=convert(folder,export_board(folder,revision,args.mode))
                if args.export_only:
                    print("Reopened", source)
                    return 0
            preview(args.mode,folder,revision,source)
        return 0
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as exc:
        print("Viewer:",exc,file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
