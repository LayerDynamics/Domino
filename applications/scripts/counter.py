import time
from itertools import count

for i in count():
    print("Python", i, flush=True)
    time.sleep(1)
