"""Only a zero argument is safe to repeat for domino_attend."""
import time


class NotRegistered(Exception):
    pass


def wait_ready(call, attempts=21, pause=time.sleep):
    for i in range(attempts):
        try:
            call(0)
            return
        except NotRegistered:
            if i+1 == attempts:
                raise
            pause(1)


def attend_once(call, pause=time.sleep):
    wait_ready(call, pause=pause)
    call(1)
