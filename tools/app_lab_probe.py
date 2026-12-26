"""App Lab bench probe. One request per process, no automatic retries."""
import time
from arduino.app_utils import App, Bridge

sent = False


def loop():
    global sent
    if sent:
        time.sleep(1)
        return
    sent = True
    seq = 1
    try:
        ack = Bridge.call("domino_attend", seq, timeout=2)
        if type(ack) is not int or ack != seq:
            raise ValueError(f"Unexpected reply {ack!r}")
        print("RPC accepted. Check LED3 blue pulse separately.", flush=True)
    except Exception as error:
        print(f"Unconfirmed request. No retry. {error}", flush=True)


App.run(user_loop=loop)
