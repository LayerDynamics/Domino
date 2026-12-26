"""Python UNO Q Studio example. Requires one explicitly granted virtual pin."""
import socket
import time

def pin(byte):
    with socket.socket(socket.AF_UNIX) as stream:
        stream.settimeout(1)
        stream.connect('/pin/io')
        stream.sendall(byte)
        return int(stream.recv(1))

while True:
    pin(b'0' if pin(b'?') else b'1')
    print('pin=' + str(pin(b'?')), flush=True)
    time.sleep(1)
