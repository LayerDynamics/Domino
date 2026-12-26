"""Quiet M1 simulator. No device access."""
import argparse
import json
import time
import uuid


class Session:
    def __init__(self, axis=True):
        self.axis = axis
        self.boot = uuid.uuid4().hex
        self.seen = set()

    def request(self, rid, text):
        if not rid.strip():
            raise ValueError("Empty request ID")
        if rid in self.seen:
            return [(0, "I01", "duplicate")]
        self.seen.add(rid)
        if " ".join(text.lower().replace(",", " ").split()) != "domino look at me":
            return [(0, "I01", "unsupported")]
        events = [(0, "I01", "quiet chat"), (0, "I02", "eyes up")]
        if self.axis:
            events.extend([(150, "I03", "tilt toward seated preset"),
                           (350, "I04", "simulated tilt reached"),
                           (1050, "I03", "tilt home"),
                           (1250, "I04", "simulated home")])
        else:
            events.append((150, "I04", "tilt unavailable"))
        return events + [(1250, "I02", "eyes idle")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="?", default="Domino, look at me")
    parser.add_argument("--no-axis", action="store_true")
    parser.add_argument("--retry", action="store_true")
    args = parser.parse_args()
    session = Session(not args.no_axis)
    rid = uuid.uuid4().hex
    for _ in range(1 + int(args.retry)):
        start = time.monotonic()
        for ms, interface, event in session.request(rid, args.text):
            time.sleep(max(0, start + ms / 1000 - time.monotonic()))
            print(json.dumps(dict(mode="SIM", boot=session.boot, request_id=rid,
                                  elapsed_ms=round((time.monotonic()-start)*1000),
                                  interface=interface, event=event)), flush=True)


if __name__ == "__main__":
    main()
