#!/usr/bin/env python3
"""Inspect UNO Q native audio. Never enable routes or alter the running sketch.

Default is read-only. --exercise requires a bench with dummy loads and a verified
1.8 V primary MI2S wiring assignment. It sends silence and discards input on the
device. A transport pass still requires probing JMISC and checking actual signals.
"""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

# Linux dt-bindings/sound/qcom,q6dsp-lpass-ports.h
PRIMARY_RX, PRIMARY_TX = 16, 17


def require(cond, detail):
    if not cond:
        raise ValueError(detail)


def cells(path):
    raw = path.read_bytes()
    return struct.unpack(f">{len(raw)//4}I", raw)


def enabled(node):
    return not (node/'status').exists() or (node/'status').read_bytes().rstrip(b'\0') in (b'ok', b'okay')


def device_tree(tree):
    require(b'arduino,imola' in (tree/'compatible').read_bytes().split(b'\0'), 'Wrong board')
    sound = tree/'sound'
    require(enabled(sound), 'Disabled sound card')
    providers = [p.parent for p in tree.glob('soc*/remoteproc*/**/dais/compatible')
                 if b'qcom,q6afe-dais' in p.read_bytes().split(b'\0') and enabled(p.parent)]
    require(len(providers) == 1, 'Cannot identify unique Q6AFE DAI provider')
    provider, = providers
    handle, = cells(provider/'phandle')
    links, lines = {}, {}
    for cpu in sorted(sound.glob('*/cpu/sound-dai')):
        link = cpu.parent.parent
        if enabled(link) and enabled(cpu.parent):
            data = cells(cpu)
            if len(data) == 2 and data[0] == handle:
                name = (link/'link-name').read_text().strip('\0')
                print('AFE', data[1], name)
                links[data[1]] = link
    for reg in provider.glob('*/reg'):
        if enabled(reg.parent) and (reg.parent/'qcom,sd-lines').is_file():
            port, = cells(reg)
            lines[port] = cells(reg.parent/'qcom,sd-lines')
    print('Configured data lines', lines)
    return links, lines


def validate(links, lines, routes):
    missing = {PRIMARY_RX, PRIMARY_TX} - set(links)
    require(not missing, f'Missing primary MI2S DAI links {sorted(missing)}. PCM frontends alone cannot establish duplex.')
    rx, tx = lines.get(PRIMARY_RX), lines.get(PRIMARY_TX)
    require((rx, tx) in (((0,), (1,)), ((1,), (0,))), 'Need separate confirmed SD0 and SD1 assignments')
    print(f'Playback SD{rx[0]}, capture SD{tx[0]}')
    require(all(len(route) == 1 for route in routes), 'Expected one active primary mixer route per direction')
    return rx[0]


def mixers():
    data = subprocess.check_output(['amixer','-c','0','contents'], text=True, timeout=5)
    routes = [[], []]
    for section in re.split(r'(?m)^numid=', data):
        if not re.search(r'(?m)^\s*: values=on\s*$', section):
            continue
        for i, pattern in enumerate((r"PRI_MI2S_RX Audio Mixer MultiMedia(\d+)", r"MultiMedia(\d+) Mixer PRI_MI2S_TX")):
            match = re.search("name='" + pattern + "'", section)
            if match:
                routes[i].append(int(match.group(1)))
    print('Active primary playback and capture frontends', routes)
    return routes


def pcm_paths(routes):
    paths = []
    for direction, route in zip('pc', routes):
        matches = [p.parent for p in Path('/proc/asound/card0').glob(f'pcm*{direction}/info')
                   if re.search(rf'(?m)^id: MultiMedia{route[0]}\b', p.read_text())]
        require(len(matches) == 1, f'Cannot bind frontend {route} to hardware PCM {direction}')
        pcm, = matches
        sub = pcm/'sub0'
        require((sub/'status').read_text().strip() == 'closed', f'{pcm} in use')
        paths.append((pcm.name[3:-1], sub))
    return paths


def concurrent(paths):
    # Both streams have a six-second device-side limit even if ADB disconnects.
    processes = []
    try:
        for (device, _), tool, endpoint in zip(paths, ('aplay','arecord'), ('/dev/zero','/dev/null')):
            cmd = [tool,'--fatal-errors','-D',f'hw:0,{device}','-t','raw','-f','S32_LE',
                   '-r','48000','-c','2','-d','6']
            with open(endpoint,'rb' if tool == 'aplay' else 'wb') as stream:
                processes.append(subprocess.Popen(cmd, stdin=stream if tool == 'aplay' else subprocess.DEVNULL,
                                                  stdout=stream if tool == 'arecord' else subprocess.DEVNULL))
        start = time.monotonic()
        previous = {}
        for _ in range(3):
            time.sleep(1)
            for proc, (_, sub) in zip(processes, paths):
                status = (sub/'status').read_text()
                params = (sub/'hw_params').read_text()
                require(proc.poll() is None and re.search(r'(?m)^state:\s+RUNNING$',status)
                        and re.search(rf'(?m)^owner_pid\s*:\s*{proc.pid}$', status), f'{sub} not running under tester')
                require(all(re.search(rf'(?m)^{k}:\s*{v}\b',params) for k,v in
                            [('rate','48000'),('channels','2'),('format','S32_LE')]), 'PCM parameters changed')
                pointer = int(re.search(r'hw_ptr\s*:\s*(\d+)',status).group(1))
                require(pointer > previous.get(sub, -1), f'Stalled {sub}')
                previous[sub] = pointer
                print(sub, 'RUNNING', pointer)
        for proc in processes:
            require(proc.wait(timeout=6) == 0, 'PCM error or XRUN')
        require(5 <= time.monotonic() - start <= 10, 'Unexpected test duration')
    finally:
        for proc in processes:
            if proc.poll() is None:
                proc.kill()
            proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', default=os.environ.get('ANDROID_SERIAL'))
    parser.add_argument('--exercise', choices=('playback-sd0','playback-sd1'),
                        help='Confirmed bench wiring. Use only with safe dummy loads.')
    args = parser.parse_args()
    if sys.argv[0] != '-':
        if not args.serial or not args.serial.strip():
            parser.error('Set ANDROID_SERIAL or pass --serial')
        command = ['adb','-s',args.serial,'shell','-T','python3','-B','-']
        if args.exercise:
            command += ['--exercise', args.exercise]
        result = subprocess.run(command, input=Path(__file__).read_bytes(), timeout=30)
        return result.returncode
    print(os.uname().release)
    links, lines = device_tree(Path('/sys/firmware/devicetree/base'))
    print(Path('/proc/asound/cards').read_text(), Path('/proc/asound/pcm').read_text())
    require(re.search(r'^\s*0 \[.*?\].*Arduino-Imola', Path('/proc/asound/cards').read_text()), 'Expected built-in card 0')
    routes = mixers()
    rx = validate(links, lines, routes)
    paths = pcm_paths(routes)
    if not args.exercise:
        print('Route preflight only. Duplex remains untested.')
        return 0
    require(args.exercise == f'playback-sd{rx}', 'Stop. Data direction conflicts with bench wiring.')
    concurrent(paths)
    require(mixers() == routes, 'Mixer routing changed during test')
    print('PASS simultaneous PCM transport only. Verify WS 48 kHz, SCK 3.072 MHz, both lanes and channels externally.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError, struct.error, AttributeError) as exc:
        sys.exit(f'Native duplex unverified. {exc}')
