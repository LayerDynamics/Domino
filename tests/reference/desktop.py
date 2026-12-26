"""Local Domino bench. Only allowlisted commands can cross USB."""
import json
# Transport allowlist only. The native service owns all state and decisions.
COMMANDS = ('status','greet','quiet','resume','forget-learning',
            'more-calm','less-calm','more-curious','less-curious','more-playful','less-playful')
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import os
import secrets
import subprocess
import sys
import webbrowser

TOKEN = secrets.token_hex(24)
PAGE = Path(__file__).parents[2].joinpath('desktop/frontend/face.html').read_text().replace('ACTION_TOKEN', TOKEN).encode()


def board(command):
    if command not in COMMANDS:
        raise ValueError(command)
    serial = os.environ.get("ANDROID_SERIAL", "").strip()
    if not serial:
        return {"accepted": False, "offline": True}
    try:
        p = subprocess.run(['adb','-s',serial,'shell',
                            '/home/arduino/domino/companionctl '+command],
                           capture_output=True, text=True, timeout=34)
        state=json.loads(p.stdout)
        if p.returncode == 0 and isinstance(state,dict) and state.get('version')==1:
            return state
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    return {'accepted':False,'offline':True}


class Bench(BaseHTTPRequestHandler):
    def respond(self, data, mime):
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != '/' or self.headers.get('Host') != self.server.address:
            return self.send_error(404)
        self.respond(PAGE, 'text/html; charset=utf-8')

    def do_POST(self):
        if (self.path[1:] not in COMMANDS or self.headers.get('Host') != self.server.address
                or self.headers.get('X-Domino') != TOKEN):
            return self.send_error(403)
        self.respond(json.dumps(board(self.path[1:])).encode(), 'application/json')


if __name__ == '__main__':
    with HTTPServer(('127.0.0.1',63064), Bench) as server:
        server.address = '127.0.0.1:%d' % server.server_port
        url = 'http://' + server.address + '/'
        print(url, flush=True)
        if '--no-browser' not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
