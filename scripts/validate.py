#!/usr/bin/env python3
"""Check data/events.json before it is published. Exits 1 with a list of problems."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "events.json"
CATS = {"gov", "corp", "lab", "mkt", "dev", "fin", "voice", "rumor"}
STATUSES = {"ok", "rep", "un", "den"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
URL_RE = re.compile(r"^https://[^\s\"'<>`]+$")


def bi(x):
    return isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in ("en", "zh"))


def main() -> int:
    errs = []
    try:
        d = json.loads(DATA.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"events.json is not valid JSON: {e}")
        return 1
    tomorrow = (dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date() + dt.timedelta(days=1)).isoformat()
    try:
        dt.date.fromisoformat(d.get("updated", ""))
    except ValueError:
        errs.append("updated: not a YYYY-MM-DD date")
    if not (isinstance(d.get("status"), dict) and bi(d["status"].get("lvl")) and bi(d["status"].get("text"))):
        errs.append("status: needs lvl and text with en and zh")
    sources = d.get("sources", {})
    for k, v in sources.items():
        name = v.get("name") if isinstance(v, dict) else None
        if not (isinstance(name, str) and name.strip()) and not bi(name):
            errs.append(f"source {k}: bad name")
        if not URL_RE.match(str((v or {}).get("url", ""))):
            errs.append(f"source {k}: url must be https:// with no quotes or spaces")
    seen = set()
    for i, e in enumerate(d.get("events", [])):
        eid = e.get("id", f"#{i}")
        if not ID_RE.match(str(eid)):
            errs.append(f"event {eid}: bad id")
        if eid in seen:
            errs.append(f"event {eid}: duplicate id")
        seen.add(eid)
        try:
            dt.date.fromisoformat(e.get("d", ""))
            if e["d"] > tomorrow:
                errs.append(f"event {eid}: date in the future")
        except (ValueError, TypeError, KeyError):
            errs.append(f"event {eid}: d must be YYYY-MM-DD")
        if e.get("cat") not in CATS:
            errs.append(f"event {eid}: cat must be one of {sorted(CATS)}")
        if e.get("st") not in STATUSES:
            errs.append(f"event {eid}: st must be one of {sorted(STATUSES)}")
        if not bi(e.get("title")) or not bi(e.get("text")):
            errs.append(f"event {eid}: title and text need en and zh")
        if "t" in e and not bi(e["t"]):
            errs.append(f"event {eid}: t needs en and zh")
        src = e.get("src")
        if not isinstance(src, list) or not src:
            errs.append(f"event {eid}: needs at least one source")
        else:
            for k in src:
                if k not in sources:
                    errs.append(f"event {eid}: unknown source key {k}")
    for f in d.get("fixes", []):
        if not bi(f.get("t")):
            errs.append("fixes: each entry needs t with en and zh")
    if errs:
        print("\n".join(errs))
        return 1
    print(f"OK: {len(d['events'])} events, {len(sources)} sources, updated {d['updated']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
