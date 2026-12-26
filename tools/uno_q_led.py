"""Run the quiet attention command on the designated UNO Q via standard input."""
import argparse
from pathlib import Path
import subprocess

import os
PROBE = """
from pathlib import Path
import sys

led = Path('/sys/class/leds/unoq:user-blue1')
value = led / 'brightness'
if '[none]' not in (led / 'trigger').read_text() or value.read_text().strip() != '0':
    raise SystemExit('User LED already in use')
session = Session(axis=False)
rid = uuid.uuid4().hex
for attempt in range(2):
    for ms, interface, event in session.request(rid, sys.argv[1]):
        print(rid, interface, event, flush=True)
        if event == 'eyes up':
            try:
                value.write_text('1')
                print('Linux LED readback', value.read_text().strip(), flush=True)
                time.sleep(0.7)
            finally:
                value.write_text('0')
                print('Restored', value.read_text().strip(), flush=True)
"""

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text', nargs='?', default='Domino, look at me')
    args = parser.parse_args()
    serial = os.environ.get('ANDROID_SERIAL', '').strip()
    if not serial:
        parser.error('Set ANDROID_SERIAL to the UNO Q serial')
    source = Path(__file__).with_name('domino.py').read_text()
    code = 'import sys\nsys.argv = ["domino", ' + repr(args.text) + ']\n' + '__name__ = "domino"\n' + source + PROBE
    subprocess.run(['adb', '-s', serial, 'shell', 'python3 -B -'], input=code, text=True, check=True)
