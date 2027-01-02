"""Fail-closed CPU thermal guard for XMRig."""
import glob
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

def cpu_temperature():
    readings = []
    for path in glob.glob("/sys/class/hwmon/hwmon*/name"):
        try:
            name = Path(path).read_text().strip()
            if name not in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "bcm2835_thermal", "raspberrypi_hwmon"):
                continue
            for sensor in Path(path).parent.glob("temp*_input"):
                value = float(sensor.read_text()) / 1000
                if math.isfinite(value) and 0 < value <= 150:
                    readings.append(value)
        except (OSError, ValueError):
            continue
    for path in Path("/sys/class/thermal").glob("thermal_zone*"):
        try:
            if (path / "type").read_text().strip() not in ("x86_pkg_temp", "cpu-thermal", "cpu_thermal", "soc_thermal", "bcm2835_thermal"):
                continue
            value = float((path / "temp").read_text()) / 1000
            if math.isfinite(value) and 0 < value <= 150:
                readings.append(value)
        except (OSError, ValueError):
            continue
    return max(readings) if readings else None

def unsafe_reason(temp, limit):
    if temp is None:
        return "CPU temperature unavailable"
    if temp >= limit:
        return f"CPU temperature {temp:.1f} C reached limit {limit} C"
    return None

def stop_process(proc):
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    # Also terminate any surviving descendants, including FAST/LIGHT fallback.
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()

def main():
    with open("/data/options.json") as f:
        options = json.load(f)
    limit = options.get("thermal_limit", 60)
    if type(limit) is not int or not 40 <= limit <= 90:
        print("[thermal] Invalid limit; mining blocked", flush=True)
        return 1
    latch = Path("/data/thermal_lock")
    reset_seen = Path("/data/thermal_reset_seen")
    if not options.get("thermal_reset", False):
        reset_seen.unlink(missing_ok=True)
    elif not reset_seen.exists():
        reset_seen.touch()
        if unsafe_reason(cpu_temperature(), limit) is None:
            latch.unlink(missing_ok=True)
    if latch.exists():
        print("[thermal] Lock active; mining blocked. Clear lock explicitly after cooling.", flush=True)
        return 0
    reason = unsafe_reason(cpu_temperature(), limit)
    if reason:
        latch.touch()
        print("[thermal] " + reason + "; mining blocked", flush=True)
        return 0
    proc = subprocess.Popen(["/bin/bash", "/run.sh"], start_new_session=True)
    def shutdown(signum, frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    try:
        while proc.poll() is None:
            reason = unsafe_reason(cpu_temperature(), limit)
            if reason:
                latch.touch()
                print("[thermal] " + reason + "; stopping mining", flush=True)
                return 0
            time.sleep(2)
        return proc.returncode
    finally:
        stop_process(proc)

if __name__ == "__main__":
    sys.exit(main())
