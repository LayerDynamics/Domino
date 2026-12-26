"""Candidate RP2350B GPIO assignments. Pipe Pico SDK io_bank0.h to verify."""
from pathlib import Path
import csv
import sys

sdk = sys.stdin.read()
base = Path(__file__).parent
with (base/'carrier.csv').open() as f:
    contacts = {r['role']:r['conceptual_contact'] for r in csv.DictReader(f)}
pins = {}
for start, names, functions in [
    (0, 'link_tx link_rx link_cts link_rts', 'UART0_TX UART0_RX UART0_CTS UART0_RTS'),
    (16, 'spi_rx spi_cs spi_clk spi_tx', 'SPI0_RX SPI0_SS_N SPI0_SCLK SPI0_TX'),
    (20, 'i2c_sda i2c_scl','I2C0_SDA I2C0_SCL')]:
    for pin,(name,func) in enumerate(zip(names.split(),functions.split()), start):
        assert f'GPIO{pin}_CTRL_FUNCSEL_VALUE_{func} ' in sdk, func
        pins[pin] = name,func
for i,axis in enumerate(['base','elbow','pitch','aux']):
    for offset,roles in [(4,'step dir enable'),(22,'encA encB'),(30,'limitLow limitHigh')]:
        for j,role in enumerate(roles.split()):
            pins[offset+i*len(roles.split())+j] = axis+'_'+role,'GPIO'
pins[38] = 'request','GPIO'
pins[39] = 'fault','GPIO'
assert set(pins)==set(range(40)) and len(set(n for n,_ in pins.values()))==40
with (base/'motion_map.csv').open('w',newline='') as out:
    wr = csv.writer(out)
    wr.writerow(['GPIO','net','function','contact'])
    for i in sorted(pins):
        name,func = pins[i]
        wr.writerow([i,name,func,'internal' if i<4 else contacts[name]])
print('40 distinct GPIO, 10 mux functions checked')
