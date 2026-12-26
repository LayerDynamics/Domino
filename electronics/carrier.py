"""Logical connector worksheet. Contact numbers are conceptual, not package pins."""
import csv
from pathlib import Path

axes = ['base', 'elbow', 'pitch', 'aux']
signals = [f'{axis}_{function}' for function in
           ('step','dir','enable','encA','encB','limitLow','limitHigh') for axis in axes]
signals += ['spi_clk','spi_tx','spi_rx','spi_cs','i2c_sda','i2c_scl','request','fault']
internal = ['link_tx','link_rx','link_cts','link_rts']
assert len(set(signals + internal)) == 40
edge = []
for bank in range(2):
    row = ['GND','logic_ref','GND','logic_in','GND','logic_in','recover','debug']
    row += ['service']*6 + ['GND'] + ['motion']*8 + ['GND'] + ['motion']*8
    assert len(row)==32
    edge.extend(row)
contacts = []
motion = service = 0
for n, name in enumerate(edge):
    contact = 'AB'[n//32] + str(1+n%32)
    if name == 'motion':
        name = signals[motion]
        motion += 1
    elif name == 'service':
        service += 1
        name = 'service_' + str(service)
    elif name in ['recover','debug']:
        name = ('service_' if n<32 else 'motion_') + name
    contacts.append((contact,name))
assert (motion,service)==(32,12)
contacts += [('under'+str(i+1), name) for i,name in enumerate(signals[motion:])]
assert all(sum(net==s for _,net in contacts)==1 for s in signals)
with Path(__file__).with_suffix('.csv').open('w', newline='') as out:
    writer = csv.writer(out)
    writer.writerow(['conceptual_contact','role'])
    writer.writerows(contacts)
