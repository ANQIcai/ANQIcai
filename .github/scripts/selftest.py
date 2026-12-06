"""Eval for update_readme.py: sky states per month/hour, and README swaps (positive + negative cases)."""
import os, shutil, subprocess, sys, tempfile
from datetime import datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__))
from update_readme import sky_state

L = ZoneInfo("Europe/London")
cases = [((12, 8), "dusk"), ((12, 16), "dusk"), ((12, 12), "day"), ((12, 23), "night"), ((12, 7), "night"),
         ((6, 5), "dusk"), ((6, 20), "day"), ((6, 21), "dusk"), ((6, 22), "night"), ((3, 6), "dusk"), ((1, 0), "night")]
bad = 0
for (mo, h), want in cases:
    got = sky_state(datetime(2026, mo, 15, h, 30, tzinfo=L))
    if got != want:
        bad += 1; print("FAIL", mo, h, got, want)
here = os.path.dirname(os.path.abspath(__file__))
readme = os.path.join(here, "..", "..", "README.md")
for hour, count, want_sky, want_cat in [(12, 0, "day", "cat-office-nap.svg"), (23, 3, "night", "cat-office.svg"), (8, 0, "dusk", "cat-office-nap.svg")]:
    d = tempfile.mkdtemp(); p = os.path.join(d, "README.md"); shutil.copy(readme, p)
    env = dict(os.environ, README=p, FORCE_HOUR=str(hour), FORCE_COUNT=str(count))
    subprocess.run([sys.executable, os.path.join(here, "update_readme.py")], env=env, check=True, capture_output=True)
    t = open(p).read()
    ok = ("angelaos-banner-%s.svg" % want_sky) in t and ('assets/' + want_cat) in t and t.count("angelaos-banner-") == 1
    if not ok: bad += 1; print("FAIL swap", hour, count)
    # second run must not change anything
    before = t
    subprocess.run([sys.executable, os.path.join(here, "update_readme.py")], env=env, check=True, capture_output=True)
    if open(p).read() != before: bad += 1; print("FAIL idempotent", hour, count)
# negative: README with the banner removed must be refused, not silently edited
d = tempfile.mkdtemp(); p = os.path.join(d, "README.md"); open(p, "w").write("no images here\n")
r = subprocess.run([sys.executable, os.path.join(here, "update_readme.py")], env=dict(os.environ, README=p, FORCE_COUNT="1"), capture_output=True)
if r.returncode == 0: bad += 1; print("FAIL negative: edited a README without images")
print("selftest:", "PASS" if bad == 0 else "%d FAIL" % bad)
sys.exit(1 if bad else 0)
