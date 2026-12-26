"""Run on either native host with a fresh work directory and optional incoming profile."""
import json
import os
import platform
import select
import subprocess
import sys
from pathlib import Path

binary, adapter, directory = sys.argv[1:4]
root = Path(directory).resolve()
root.mkdir(mode=0o700)
os.environ["DOMINO_PROFILE"] = str(root / "owner")
os.environ.pop("DOMINO_MODELS", None)


def call(*args):
    return json.loads(subprocess.check_output([binary, *args], timeout=10))


def render(record):
    payload = json.dumps({"expression": record["expression"]}) + "\n"
    return subprocess.run([sys.executable, adapter], input=payload, text=True,
                          capture_output=True, timeout=4)


if len(sys.argv) == 5:
    call("import", sys.argv[4])
else:
    call("remember", "My desk plant is called Pepper")
    assert call("more-playful")["result"] == "saved"
    assert call("less-playful")["result"] == "cooldown"
    call("shape-88")
    call("quiet")

state = call("status")
assert state["mind"]["profile"]["preferences"]["playful"] == 1
assert "Pepper" in call("ask", "What's my desk plant called?")["answer"]
assert call("shape-88")["result"] == "familiar"
assert render(state).stdout == "       \n"
call("resume")
initial = call("status")["mind"]["idle_events"]
with subprocess.Popen([binary, "run", "2"], stdout=subprocess.PIPE) as scheduler:
    try:
        assert select.select([scheduler.stdout], [], [], 6)[0]
        ready = json.loads(scheduler.stdout.readline())
        assert ready == {"service": "standalone", "ready": True}
        assert select.select([scheduler.stdout], [], [], 6)[0]
        tick = json.loads(scheduler.stdout.readline())
        assert tick["idle_events"] > initial
        frame = render(tick)
        assert not frame.returncode and frame.stdout.strip()
    finally:
        scheduler.terminate()
assert call("status")["mind"]["idle_events"] > initial
for bad in (True, 6, -1, "1"):
    assert render({"expression": bad}).returncode != 0
call("quiet")
call("export", str(root / "out.json"))
print(platform.system(), platform.machine(), "adapter", frame.stdout.strip(),
      "idle", initial, tick["idle_events"], "Pepper preference=1 quiet=dark invalid=denied")
