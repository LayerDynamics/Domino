"""Single XL330 screening, no hardware I/O. Assumptions in engineering study 12."""
from pathlib import Path
import csv

gravity=9.81
supply_v=5
stall_a=1.47
estimated_torque=0.52*0.2
with Path(__file__).with_suffix('.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(('mass_g','offset_mm','gravity_Nm','rated_estimate_fraction','reserve_2x'))
    for mass in (250,350,450,550):
        for offset in (5,10,15,20,35):
            load=mass/1000*gravity*offset/1000
            w.writerow((mass,offset,round(load,4),round(load/estimated_torque,3),2*load<=estimated_torque))
print('Max offset at 450 g and 2x gravity reserve (mm)',estimated_torque/2/(.45*gravity)*1000)
print('Stall input scenario W',supply_v*stall_a)
print('Wiring loop ohms for proposed 0.15 V drop budget',.15/stall_a)
