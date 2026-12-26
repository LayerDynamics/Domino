"""Fail-closed verification of one direct producer in an isolated directory.

Run the executable directly, never a shell pipeline. Declare all model, source
and auxiliary inputs. Markers are case-sensitive literal phrases on one line.
A fresh optional report is authoritative for markers. Errors in either stream
fail the run. An interrupted run without a final result has no passing status.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone


# Some FreeCAD versions report uncaught exceptions but exit zero.
_FAILURE = re.compile(
    r"\b\w+(?:Error|Exception):|\bFound [1-9]\d* (?:DRC violations|unconnected pads|Footprint errors)|"
    r"\bErrors\s+[1-9]\d*\b|^\s*\d+:\d+:\d+\s+(?:FAIL|ERROR|FATAL)\b|"
    r"Traceback \(most recent call last\)|Exception while processing file|"
    r"\b(?:AssertionError|SyntaxError|RuntimeError|SystemExit|Segmentation fault)\b|"
    r"^\s*(?:FAIL(?:ED|URE)?|FATAL|ERROR|INVALID|HIT|NOT PASS)\b|"
    r"\bDetected overlaps\s+[1-9]\d*\b|\b[1-9]\d*\s+(?:intersections|invalid)\b|"
    r"\b(?:Unresolved geometry|Missing)\s+\[(?!\])",
    re.IGNORECASE,
)


def _digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _inspect(path, markers, errors):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or indirect output {path}")
    pending = {m: re.compile(r"(?<!\w)" + re.escape(m) + r"(?!\w)") for m in markers}
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for number, line in enumerate(stream, 1):
            if _FAILURE.search(line):
                errors.append(f"{path.name}:{number} failure: {line.strip()[:240]}")
                break
            for marker in tuple(pending):
                if pending[marker].search(line):
                    del pending[marker]
    errors.extend(f"Missing marker {m!r} in {path.name}" for m in pending)


def run(argv, *, out: Path, inputs: list[Path], required: list[str],
        env: dict, report: Path | None = None) -> int:
    """Return nonzero producer status verbatim, or 1 on verification failure.

    The caller supplies a new run directory. Relative report paths are inside
    that directory. The current environment is inherited with env overrides.
    """
    out = Path(out).absolute()
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        print(f"Cannot create fresh verification directory: {exc}", file=sys.stderr)
        return 1

    console = out / "console.log"
    log = out / report if report is not None else console
    errors = []
    args = [os.fspath(a) for a in argv]
    result = dict(argv=args, cwd=os.getcwd(), required=required, report=str(log),
                  started_at=datetime.now(timezone.utc).isoformat(),
                  errors=errors, inputs={}, after={}, exit_code=None)
    code = None
    try:
        if not inputs or not required or not all(m.strip() for m in required):
            raise ValueError("Provide input files and positive completion markers")
        if os.path.lexists(log):
            raise ValueError(f"Refusing pre-existing report {log}")
        paths = [Path(p).absolute() for p in inputs]
        result["inputs"] = {str(p): _digest(p) for p in paths}
        with console.open("xb") as stream:
            code = subprocess.run(args, env={**os.environ, **env}, stdout=stream,
                                  stderr=subprocess.STDOUT, check=False).returncode
            result["exit_code"] = code
            os.fsync(stream.fileno())
        if code:
            errors.append(f"Producer exited {code}")
        result["after"] = {str(p): _digest(p) for p in paths}
        if result["inputs"] != result["after"]:
            errors.append("Inputs changed during verification")
        if console != log:
            _inspect(console, [], errors)
        _inspect(log, required, errors)
        result["outputs"] = {str(p): _digest(p) for p in {console, log}}
    except (ValueError, OSError) as exc:
        errors.append(str(exc))

    result["status"] = "failed" if errors else "passed"
    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    tmp = out / "result.tmp"
    with tmp.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    tmp.replace(out / "result.json")
    if errors:
        print(f"Verification failed ({out}): {'; '.join(errors)}", file=sys.stderr)
    return code or int(bool(errors))
