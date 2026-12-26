"""Optional client on the board host. No daemon or Docker socket inside apps."""
import json
from pathlib import Path
import subprocess

def status():
    result = subprocess.run([Path.home()/'domino'/'companionctl', 'status'],
                            check=True, capture_output=True, timeout=34)
    state = json.loads(result.stdout)
    if not isinstance(state, dict) or state.get('version') != 1:
        raise ValueError('Unknown Domino schema')
    return state

def pin(value=None):
    """Read or drive the single simulated pin assigned by UNO Q Studio."""
    import socket
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(1)
        sock.connect('/pin/io')
        sock.sendall(b'?' if value is None else b'1' if value else b'0')
        raw = sock.recv(1)
        if raw not in (b'0', b'1'):
            raise OSError('Pin busy or power off')
        return int(raw)
