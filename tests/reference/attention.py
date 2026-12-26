"""Local router transport. Acknowledgments describe RPC delivery, not light output."""
import socket
import sys

import msgpack
from readiness import wait_ready, NotRegistered


def rpc(method, value):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(3)
        client.connect('/run/arduino-router.sock')
        client.sendall(msgpack.packb([0, 1, method, [value]]))
        decoder = msgpack.Unpacker(raw=False)
        while True:
            data = client.recv(4096)
            if not data:
                raise ConnectionError('Router disconnected')
            decoder.feed(data)
            for reply in decoder:
                if reply == [1, 1, [2, f'method {method} not available'], None]:
                    raise NotRegistered(method)
                if len(reply)!=4 or reply[:3]!=[1,1,None] or type(reply[3]) is not int:
                    raise RuntimeError(f'Unexpected response {reply!r}')
                return reply[3]


def pulse(sequence):
    if rpc('domino_attend', sequence)!=sequence:
        raise RuntimeError('Wrong acknowledgment')


def display(mode):
    result=rpc('domino_face', mode)
    if mode and result!=mode:
        raise RuntimeError('Expression rejected')
    return result


if __name__=='__main__':
    if sys.argv[1:] == ['--ready']:
        wait_ready(pulse)
        print('STM32 ready')
    elif sys.argv[1:] == ['--frame']:
        print('Last matrix mode',display(0))
    else:
        raise SystemExit('Use companionctl greet')
