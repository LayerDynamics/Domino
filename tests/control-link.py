"""Exercise the actual serial probe against a separately clocked UART fixture."""
import json
import os
import pty
import select
import subprocess
import sys
import termios
import time


def report(**changes):
    data = dict(boot=3871234567, count=4294967295, missed=0, peer=True,
                peer_boot=185, peer_seq=29)
    data.update(changes)
    return json.dumps(data).encode() + b"\r\n"


def exercise(frames, error=None):
    master, slave = pty.openpty()
    original = termios.tcgetattr(slave)
    try:
        with subprocess.Popen([sys.argv[1], os.ttyname(slave), str(len(frames))],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            for frame in frames:
                assert select.select([master], [], [], 2)[0], "no UART query"
                assert os.read(master, 64) == b"?"
                assert termios.tcgetattr(slave)[4] == termios.B115200
                if frame:
                    os.write(master, frame[:5])
                    time.sleep(.015)
                    os.write(master, frame[5:])
            out, err = child.communicate(timeout=2)
            if error:
                assert child.returncode and error in err, (out, err)
            else:
                assert child.returncode == 0 and not err, err
                assert list(map(json.loads, out.splitlines())) == list(map(json.loads, frames))
            # Darwin marks pending canonical input for reprocessing on mode switch.
            if sys.platform == "darwin":
                os.set_blocking(slave, False)
                try:
                    os.read(slave, 1)
                except BlockingIOError:
                    pass
            assert original == termios.tcgetattr(slave), (original, termios.tcgetattr(slave))
            print(error.decode() if error else out.decode().strip())
    finally:
        os.close(master)
        os.close(slave)


exercise([report(), report(count=2, peer_seq=30)])
exercise([None], b"Control timeout")
exercise([b"{}\n"], b"missing field")
exercise([b"x"*257+b"\n"], b"oversized")
exercise([report(peer=False)], b"peer offline")
exercise([report(), report()], b"stale")
exercise([report(), report(count=2, missed=1)], b"missed")
for field in ("boot", "peer_boot"):
    exercise([report(), report(count=2, **{field: 9})], b"rebooted")
