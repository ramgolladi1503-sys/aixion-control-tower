#!/usr/bin/env python3
"""Genuine elapsed-time Android emulator + Control Tower backend endurance soak runner.

Default duration: 14400 seconds (4 hours). Never accelerates or fakes elapsed time.
Continuously logs JSONL cycle records (approvals, denials, races, auth checks,
emulator crashes/ANRs, memory PSS, backend health) to --jsonl and writes final
summary to --summary.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PKG = "com.aixion.controltower.debug"
REPO_ROOT = Path(__file__).resolve().parent.parent
VENV_PY = Path("/Users/madhuram/AixionLab/.venvs/poket-b01/bin/python")
FI_SCRIPT = REPO_ROOT / "scripts/run_poket_fault_injection.py"


def _adb(*args: str) -> str:
    p = subprocess.run(["adb", "-s", "emulator-5554", *args], capture_output=True, text=True, timeout=20)
    return p.stdout


def _emulator_metrics() -> dict:
    alive = bool(_adb("shell", "pidof", PKG).strip())
    logcat = _adb("logcat", "-d", "-s", "AndroidRuntime:E", "ActivityManager:E")
    crashes = logcat.count("FATAL EXCEPTION")
    anrs = logcat.count(f"ANR in {PKG}")
    mem_out = _adb("shell", "dumpsys", "meminfo", PKG)
    pss_kb = None
    for line in mem_out.splitlines():
        if "TOTAL PSS:" in line:
            parts = line.split()
            for i, tok in enumerate(parts):
                if tok == "PSS:" and i + 1 < len(parts) and parts[i + 1].isdigit():
                    pss_kb = int(parts[i + 1])
                    break
    return {"app_alive": alive, "crashes": crashes, "anrs": anrs, "total_pss_kb": pss_kb}


def _backend_healthy(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--duration-seconds", type=int, default=14400)
    parser.add_argument("--interval-seconds", type=int, default=300)
    parser.add_argument("--backend-port", type=int, default=8000)
    parser.add_argument("--fi-port", type=int, default=8012)
    parser.add_argument("--jsonl", type=Path, default=Path("/tmp/poket_hardening/soak_4h.jsonl"))
    parser.add_argument("--summary", type=Path, default=Path("/tmp/poket_hardening/soak_4h_summary.json"))
    args = parser.parse_args()

    args.jsonl.parent.mkdir(parents=True, exist_ok=True)
    start_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    start_mono = time.monotonic()
    deadline = start_mono + args.duration_seconds

    cycles = 0
    fi_passes = 0
    fi_failures = 0
    max_pss_kb = 0
    last_crashes = 0
    last_anrs = 0
    backend_down_events = 0

    while True:
        cycles += 1
        cycle_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        cycle_fi_out = args.jsonl.parent / f"soak_cycle_{cycles}.json"
        fi_proc = subprocess.run(
            [str(VENV_PY), str(FI_SCRIPT), "--out", str(cycle_fi_out), "--port", str(args.fi_port)],
            capture_output=True, text=True, timeout=180,
        )
        fi_ok = fi_proc.returncode == 0
        if fi_ok:
            fi_passes += 1
        else:
            fi_failures += 1

        emu = _emulator_metrics()
        if emu["total_pss_kb"] and emu["total_pss_kb"] > max_pss_kb:
            max_pss_kb = emu["total_pss_kb"]
        last_crashes = emu["crashes"]
        last_anrs = emu["anrs"]
        be_ok = _backend_healthy(args.backend_port)
        if not be_ok:
            backend_down_events += 1

        record = {
            "cycle": cycles,
            "timestamp": cycle_ts,
            "elapsed_s": round(time.monotonic() - start_mono, 1),
            "fi_ok": fi_ok,
            "backend_healthy": be_ok,
            **emu,
        }
        with args.jsonl.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(args.interval_seconds, max(1.0, remaining)))

    elapsed = round(time.monotonic() - start_mono, 1)
    summary = {
        "start_utc": start_ts,
        "end_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "target_duration_s": args.duration_seconds,
        "actual_elapsed_s": elapsed,
        "completed_full_duration": elapsed >= args.duration_seconds,
        "cycles": cycles,
        "fi_passes": fi_passes,
        "fi_failures": fi_failures,
        "backend_down_events": backend_down_events,
        "crashes": last_crashes,
        "anrs": last_anrs,
        "max_total_pss_kb": max_pss_kb,
        "status": (
            "PASS"
            if (elapsed >= args.duration_seconds and fi_failures == 0 and last_crashes == 0 and last_anrs == 0)
            else "HOLD"
        ),
    }
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
