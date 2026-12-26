"""Render Domino's version 1 expression stream on a text terminal."""
import json
import sys

frames = {1: "[ o o ]", 2: "[ O O ]", 3: "[ ^ - ]", 4: "[ - - ]", 5: "       "}
for number, line in enumerate(sys.stdin, 1):
    try:
        record = json.loads(line)
        if record == {"service": "standalone", "ready": True}:
            continue
        mode = record["expression"]
        if type(mode) is not int or mode not in frames:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        sys.exit(f"invalid expression on line {number}")
    print(frames[mode], flush=True)
