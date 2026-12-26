"""Check proposed ESP32-C6 DevKitC-1 v1.2 to Pico 2 harness against motion map."""
import csv
from pathlib import Path
root=Path(__file__).parent
with (root/'motion_map.csv').open() as f:
    motion={row['function']:int(row['GPIO']) for row in csv.DictReader(f)}
pico={0:1,1:2,2:4,3:5}
headers={18:10,19:9,20:8,21:7}
rows=[('J3.1','GND','reference','GND',3,'ground')]
for c6,send,receive in [(18,'TX','RX'),(19,'RX','TX'),(20,'RTS','CTS'),(21,'CTS','RTS')]:
    gp=motion['UART0_'+receive]
    assert (send in ('TX','RTS')) != (receive in ('TX','RTS'))
    rows.append((f'J3.{headers[c6]}',f'IO{c6} UART1_{send}',
                 'C6 to Pico' if send in ('TX','RTS') else 'Pico to C6',
                 f'GP{gp} UART0_{receive}',pico[gp],'flow' if c6>=20 else 'data'))
assert len({r[0] for r in rows})==len({r[4] for r in rows})==5
with (root/'bench_link.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['DevKitC header','service','direction','motion','Pico 2 pin','stage'])
    w.writerows(rows)
