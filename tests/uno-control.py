"""Run installed domino-link on a physical UNO Q against the host C6 service."""
import json
import shlex
import subprocess
import sys

REMOTE = """
import os, pty, select, subprocess, sys
master, slave = pty.openpty()
with subprocess.Popen([os.path.expanduser('~/domino/bin/domino-link'),
                       os.ttyname(slave), '10'], stdout=subprocess.PIPE,
                      stderr=subprocess.PIPE) as client:
    while client.poll() is None:
        if select.select([master], [], [], .05)[0]:
            query = os.read(master, 64)
            assert query == b'?'
            os.write(1, query)
            frame = sys.stdin.buffer.readline(260)
            assert frame.endswith(b'\\n')
            os.write(master, frame)
    out, err = client.communicate()
    print(json.dumps([client.returncode, out.decode(), err.decode()]), file=sys.stderr)
"""
serial, service = sys.argv[1:]
for scenario in ('online', 'unplug'):
    with subprocess.Popen([service, scenario], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as controller:
        try:
            result = subprocess.run(
                ['adb', '-s', serial, 'shell', '-T',
                 'python3 -c ' + shlex.quote('import json\n' + REMOTE)],
                stdin=controller.stdout, stdout=controller.stdin,
                stderr=subprocess.PIPE, timeout=12)
            if result.returncode:
                raise RuntimeError(result.stderr)
            code, output, error = json.loads(result.stderr)
            rows = [json.loads(line) for line in output.splitlines()]
            print(serial, scenario, len(rows), rows[0], rows[-1], error)
            assert rows[0]['peer'] and rows[-1]['count'] > rows[0]['count']
            assert rows[-1]['peer_seq'] != rows[0]['peer_seq']
            if scenario == 'online':
                assert code == 0 and len(rows) == 10 and all(r['peer'] for r in rows)
            else:
                assert code and 'peer offline' in error and not rows[-1]['peer']
        finally:
            controller.stdin.close()
            controller.wait(timeout=3)
