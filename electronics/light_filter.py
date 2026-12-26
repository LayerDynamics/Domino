"""Offline VEML7700 sample qualification. No writes to the robot."""
from pathlib import Path
import csv


class Light:
    address=0x10
    register=0x04

    def __init__(self, dim, bright):
        if not 0<dim<bright<65535:
            raise ValueError('Need calibrated thresholds in counts')
        self.dim,self.bright=dim,bright
        self.mode=self.pending=self.last=None
        self.count=0

    def sample(self, timestamp, data):
        if self.last is not None and timestamp<=self.last:
            return None
        if self.last is not None and timestamp-self.last>15:
            self.count=0
        if self.last is not None and timestamp-self.last<5:
            return None
        self.last=timestamp
        if data is None or len(data)!=2 or data==bytes([255,255]):
            self.count=0
            return None
        raw=int.from_bytes(data,'little')
        candidate='dim' if raw<=self.dim else 'bright' if raw>=self.bright else None
        if candidate is None or candidate==self.mode:
            self.count=0
            return None
        self.count=self.count+1 if candidate==self.pending else 1
        self.pending=candidate
        if self.count>=3:
            self.mode=candidate
            self.count=0
            return candidate
        return None


if __name__=='__main__':
    with Path(__file__).with_name('motion_map.csv').open() as f:
        bus={row['function']:row['GPIO'] for row in csv.DictReader(f)}
    with Path(__file__).with_name('light_link.csv').open() as f:
        for row in list(csv.DictReader(f))[2:]:
            pin,func=row['custom_motion_candidate'].split()
            assert pin=='GP'+bus[func]
    light=Light(100,300)
    trace=[90,90,None,90,90,90,200,300,200,330,65535,340,340,340]
    result=[light.sample(i*5,None if n is None else n.to_bytes(2,'little')) for i,n in enumerate(trace)]
    assert [(i,x) for i,x in enumerate(result) if x]==[(5,'dim'),(13,'bright')]
    assert light.sample(0,b'') is None
    print('Bus map and synthetic sequence passed',result)
