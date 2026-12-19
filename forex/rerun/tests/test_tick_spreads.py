"""tick_spreads.py does all its work at import time, so it is run as a script (subprocess) from a temporary copy,
with a few synthetic Dukascopy tick hours. Nothing outside tmp_path is read or written."""
import json
import lzma
import os
import shutil
import struct
import subprocess
import sys

import pytest

HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def write_ticks(path, ticks):
    """ticks: (ms into the hour, ask points, bid points); the file format is 5 big-endian uint32 per tick."""
    blob = b"".join(struct.pack(">IIIII", ms, ask, bid, 1, 1) for ms, ask, bid in ticks)
    path.write_bytes(lzma.compress(blob))


@pytest.fixture
def run(tmp_path):
    work = tmp_path / "rerun"
    (work / "out").mkdir(parents=True)
    ticks = tmp_path / "raw" / "dukascopy_ticks"
    ticks.mkdir(parents=True)
    shutil.copy(os.path.join(HERE, "tick_spreads.py"), work / "tick_spreads.py")
    # winter day: London = UTC, so 13:00 London is the top of the 13h file
    write_ticks(ticks / "EURUSD_2024-01-10_13.bi5", [(0, 110010, 110000), (30000, 110020, 110000)])
    # USDJPY exit 01:30 UTC: last tick at or before is the 1.5 pip one
    write_ticks(ticks / "USDJPY_2024-01-10_01.bi5", [(0, 146012, 146000), (1700000, 146015, 146000)])
    # USDJPY 00:55 UTC Tokyo fix: mid 146.005 at the fix, 145.975 five seconds later
    write_ticks(ticks / "USDJPY_2024-01-10_00.bi5", [(3300000, 146010, 146000), (3305000, 145980, 145970)])
    (ticks / "USDJPY_2024-01-11_00.bi5").write_bytes(b"")          # empty hour is ignored
    r = subprocess.run([sys.executable, "-I", str(work / "tick_spreads.py")], capture_output=True, text=True,
                       cwd=str(tmp_path), timeout=60)
    assert r.returncode == 0, r.stderr
    return work, r.stdout


def test_exit_spread_medians_in_pips(run):
    work, _ = run
    out = json.load(open(work / "out" / "measured_spreads.json"))
    assert out["euro_short"]["exit_spread_median"] == pytest.approx(1.0)      # 10 points of 1e-5 = 1 pip
    assert out["yen_short"]["exit_spread_median"] == pytest.approx(1.5)       # 0.015 / 0.01
    assert out["euro_short"]["n"] == 1 and out["yen_short"]["n"] == 1


def test_report_lists_spreads_and_tokyo_fix_drop(run):
    work, stdout = run
    txt = open(work / "out" / "tick_spreads.txt").read()
    assert txt.strip() == stdout.strip()
    assert "| euro_short exit (13:00 London) | 1 | 1.00 |" in txt
    assert "| yen_short exit (01:30 UTC) | 1 | 1.50 |" in txt
    # price mid fell 0.03 yen = 3 pips five seconds after the fix, 0 after one second
    assert "| mean | +0.00 | +3.00 | +3.00 | +3.00 | +3.00 |" in txt
