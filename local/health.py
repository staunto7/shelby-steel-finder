"""Fail (so GitHub emails the owner) when a source has gone 3+ days without fresh data.

A source can quietly fall back to its cached listings when its site changes or moves; this catches that.
Run by the scheduled refresh on GitHub; safe to run by hand: python3 local/health.py
"""
import datetime as dt, json, sys
from pathlib import Path

site = Path(__file__).resolve().parent.parent / "site"
data = json.loads((site / "data.json").read_text())
now = dt.datetime.now(dt.timezone.utc)
problems = []
for name, s in data.get("sources", {}).items():
    age = now - dt.datetime.fromisoformat(s["updated"])
    if age > dt.timedelta(days=3):
        problems.append(f"{name}: last fresh data {age.days} days ago")
    elif not s.get("count"):
        problems.append(f"{name}: no events")
for p in problems:
    print("::error::" + p)
print("all sources fresh" if not problems else f"{len(problems)} source(s) need a look; see REFRESH.md")
sys.exit(1 if problems else 0)
