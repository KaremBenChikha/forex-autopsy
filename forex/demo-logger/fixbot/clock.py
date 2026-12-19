"""Wall clock, precise waiting (sleep then spin) and the clock-sync check."""
import re
import shutil
import subprocess
import time

from . import config as C


class SystemClock:
    def now_ns(self):
        return time.time_ns()

    def sleep(self, seconds):
        time.sleep(seconds)


def wait_until(clock, target_ns, spin_ns=30_000_000):
    """Sleep until spin_ns before target, then busy-wait so the next line runs at target (or just after)."""
    while True:
        rem = target_ns - clock.now_ns()
        if rem <= 0:
            return
        if rem > spin_ns:
            clock.sleep((rem - spin_ns) / 1e9)


_UNIT = {"ns": 1e-6, "us": 1e-3, "\u00b5s": 1e-3, "ms": 1.0, "s": 1000.0, "min": 60000.0}


def parse_timesyncd_offset(text):
    """'Offset: -3.143ms' (timedatectl timesync-status) -> -3.143 (ms), None if absent."""
    m = re.search(r"Offset:\s*([+-]?[\d.]+)\s*(ns|us|\u00b5s|ms|s|min)\b", text)
    return float(m.group(1)) * _UNIT[m.group(2)] if m else None


def parse_chrony_offset(text):
    """'System time : 0.000012345 seconds fast of NTP time' -> ms (positive = local clock ahead)."""
    m = re.search(r"System time\s*:\s*([\d.]+) seconds (fast|slow)", text)
    if not m:
        return None
    v = float(m.group(1)) * 1000
    return v if m.group(2) == "fast" else -v


def ntp_offset_ms():
    """Local NTP daemon's own offset estimate, or None if no daemon reports one."""
    for cmd, parse in ((["chronyc", "tracking"], parse_chrony_offset),
                       (["timedatectl", "timesync-status"], parse_timesyncd_offset)):
        if shutil.which(cmd[0]):
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
            except (OSError, subprocess.SubprocessError):
                continue
            v = parse(out)
            if v is not None:
                return v
    return None


def oanda_offset_ms(client, samples=5):
    """Server minus local clock, from the ns 'time' of pricing responses; uses the sample with the lowest RTT.
    Returns (offset_ms, rtt_ms). The true offset is within +-rtt/2 of the estimate."""
    best = None
    for _ in range(samples):
        p = client.pricing()
        rtt = p["recv_ns"] - p["send_ns"]
        off = p["server_time_ns"] - (p["send_ns"] + p["recv_ns"]) // 2
        if best is None or rtt < best[1]:
            best = (off, rtt)
    return best[0] / 1e6, best[1] / 1e6


def check_clock(client, ntp=ntp_offset_ms, limit_ms=C.MAX_CLOCK_OFFSET_MS):
    """Returns (ok, info, reason). Fails if NTP says |offset| > limit, or if OANDA's clock is provably more than
    limit away (|offset| - rtt/2 > limit)."""
    n = ntp()
    o, rtt = oanda_offset_ms(client)
    info = {"ntp_offset_ms": n, "oanda_offset_ms": round(o, 1), "oanda_rtt_ms": round(rtt, 1)}
    if n is not None and abs(n) > limit_ms:
        return False, info, f"NTP offset {n:.1f} ms exceeds {limit_ms} ms"
    if abs(o) - rtt / 2 > limit_ms:
        return False, info, f"clock differs from OANDA by {o:.1f} ms (rtt {rtt:.1f} ms), limit {limit_ms} ms"
    return True, info, ""
