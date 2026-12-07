#!/usr/bin/env python3
"""Daily updater for the Crypto Crisis Tracker.

Asks Claude (with web search and web fetch) to look for new, verifiable
developments since the last update, then validates the proposed patch and
merges it into data/events.json.

Exit codes: 0 = ran fine (changed or not), 1 = error. Whether anything
changed is visible through `git diff`; the workflow commits only then.

Usage:
  python scripts/update.py            # update data/events.json in place
  python scripts/update.py --dry-run  # print the proposed patch, write nothing
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import anthropic

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "events.json"
MODEL = os.environ.get("TRACKER_MODEL", "claude-opus-5-5")
SGT = dt.timezone(dt.timedelta(hours=8))

CATS = {"gov", "corp", "lab", "mkt", "dev", "fin", "voice", "rumor"}
STATUSES = {"ok", "rep", "un", "den"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
KEY_RE = re.compile(r"^[a-z0-9]{2,16}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
URL_RE = re.compile(r"^https://[^\s\"'<>`]+$")

SYSTEM = """You maintain an independent, bilingual (English and Simplified Chinese) news tracker about the December 2026 warnings that AI models found weaknesses in the mathematics behind today's public-key cryptography, and the effect on Bitcoin, Ethereum, banks and legacy systems.

Your job in each run: search the web for developments that are NEW since the tracker's last update, verify them, and return a small JSON patch. Accuracy matters far more than volume.

Rules:
- Only add events that actually happened and that you found in sources during this run. Never invent quotes, numbers, dates or URLs. Every URL you cite must be one you saw in search results or fetched.
- Prefer primary sources (official statements, company blogs, regulator sites, mailing lists) and fetch them when you can. Use reputable outlets otherwise.
- Reliability tag "st": "ok" = official or first-party text you read says it; "rep" = credible outlets report it but you did not see the original; "un" = rumor or a single weak source; "den" = the party involved denied it.
- Do not duplicate events already in the tracker. If new information changes an existing event (e.g. a report is now confirmed, or a figure was wrong), use "event_updates" and add a matching entry to "fixes".
- Write the en and zh texts as natural, plain, neutral prose; zh must be a faithful translation, not a summary. Keep "text" to 1-4 sentences. Say where sources disagree.
- No investment advice, no price predictions, no speculation presented as fact.
- Market events: only notable moves (large daily moves, new lows/highs, record liquidations) with figures from named sources.
- Dates are calendar dates of when the event happened; use US Eastern dates for US events. Optional "t" is a short time label like {"en":"14:00 ET","zh":"14:00 ET"}.
- "cat" is one of: gov (governments, agencies), corp (tech companies), lab (AI labs), mkt (markets), dev (developer communities), fin (banks, regulators, finance), voice (named experts and commentators), rumor.
- Set "key": 1 only for events that materially change the picture.
- Update "status" only if the overall situation changed (e.g. affected algorithms named, a practical attack shown, funds stolen). Otherwise set it to null.
- If nothing new and verifiable happened, return "no_change": true with empty lists.

Finish your answer with exactly one fenced ```json block, and nothing after it, in this shape:
{
  "no_change": false,
  "summary": "one or two sentences in English on what changed",
  "new_sources": {"shortkey": {"name": "Outlet name", "url": "https://..."}},
  "new_events": [
    {"id": "kebab-case-unique-id", "d": "YYYY-MM-DD", "t": null, "cat": "gov", "st": "rep", "key": 0,
     "title": {"en": "...", "zh": "..."}, "text": {"en": "...", "zh": "..."}, "src": ["shortkey"]}
  ],
  "event_updates": [
    {"id": "existing-id", "st": "ok", "title": null, "text": {"en": "...", "zh": "..."}, "src_add": ["shortkey"]}
  ],
  "status": null,
  "fixes": [{"t": {"en": "...", "zh": "..."}}]
}
Source keys: reuse an existing key when the URL is already listed; otherwise add a new short lowercase key (2-16 letters/digits) to "new_sources", one per distinct article URL."""


def build_prompt(data: dict, today: str) -> str:
    return (
        f"Today is {today} (Singapore time). The tracker was last updated on {data['updated']}.\n"
        f"Search for developments from {data['updated']} onward (include the last update day itself, "
        "since late-day events may be missing). Check at least: US government agencies (NSA, CISA, NIST, White House), "
        "the AI labs (Anthropic, OpenAI, Google), the nine companies of the joint statement, other governments' "
        "cyber agencies (NCSC, BSI, CSA Singapore, etc.), central banks and financial regulators, payment networks, "
        "Bitcoin and Ethereum developer discussions, and crypto market moves.\n\n"
        "Current tracker data (JSON):\n```json\n"
        + json.dumps(data, ensure_ascii=False, indent=1)
        + "\n```"
    )


def call_claude(prompt: str) -> str:
    client = anthropic.Anthropic()
    messages: list = [{"role": "user", "content": prompt}]
    tools = [
        {"type": "web_search_20260209", "name": "web_search", "max_uses": 25},
        {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 15},
    ]
    for _ in range(8):  # resume server-tool turns that pause
        with client.beta.messages.stream(
            model=MODEL,
            max_tokens=64000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            thinking={"type": "adaptive"},
            output_config={"effort": "high"},
            system=SYSTEM,
            tools=tools,
            messages=messages,
        ) as stream:
            msg = stream.get_final_message()
        print(f"stop_reason={msg.stop_reason} model={msg.model} usage={msg.usage}", file=sys.stderr)
        if msg.stop_reason == "pause_turn":
            messages.append({"role": "assistant", "content": msg.content})
            continue
        if msg.stop_reason == "refusal":
            raise RuntimeError(f"Model declined: {msg.stop_details}")
        if msg.stop_reason == "max_tokens":
            raise RuntimeError("Response hit max_tokens before finishing")
        return "".join(b.text for b in msg.content if b.type == "text")
    raise RuntimeError("Too many paused turns")


def extract_json(text: str) -> dict:
    blocks = re.findall(r"```json\s*(.*?)```", text, re.S)
    if not blocks:
        raise ValueError("No ```json block in the model's answer:\n" + text[-2000:])
    return json.loads(blocks[-1])


def bi(x, field: str, required: bool = True) -> dict | None:
    if x is None and not required:
        return None
    if not isinstance(x, dict) or not all(isinstance(x.get(k), str) and x[k].strip() for k in ("en", "zh")):
        raise ValueError(f"{field}: needs non-empty en and zh strings, got {x!r}")
    return {"en": x["en"].strip(), "zh": x["zh"].strip()}


def apply_patch(data: dict, patch: dict, today: str) -> list[str]:
    """Validate the patch and merge it into data. Returns a list of change notes."""
    notes: list[str] = []
    sources = data["sources"]
    by_id = {e["id"]: e for e in data["events"]}
    known_urls = {v["url"]: k for k, v in sources.items()}

    for k, v in (patch.get("new_sources") or {}).items():
        if not KEY_RE.match(k):
            raise ValueError(f"bad source key {k!r}")
        url = (v or {}).get("url", "")
        name = (v or {}).get("name")
        if not URL_RE.match(url):
            raise ValueError(f"bad source url for {k}: {url!r}")
        if isinstance(name, dict):
            name = bi(name, f"source {k} name")
        elif not (isinstance(name, str) and name.strip() and len(name) < 120):
            raise ValueError(f"bad source name for {k}")
        if k in sources:
            if sources[k]["url"] != url:
                raise ValueError(f"source key {k} already used for another URL")
            continue
        if url in known_urls:
            continue
        sources[k] = {"name": name, "url": url}
        known_urls[url] = k
        notes.append(f"source {k}")

    def check_src(lst, where):
        if not isinstance(lst, list) or not all(isinstance(s, str) and s in sources for s in lst):
            raise ValueError(f"{where}: unknown source keys {lst!r}")
        return list(dict.fromkeys(lst))

    for e in patch.get("new_events") or []:
        eid = e.get("id", "")
        if not ID_RE.match(eid) or eid in by_id:
            raise ValueError(f"bad or duplicate event id {eid!r}")
        d = e.get("d", "")
        if not DATE_RE.match(d) or d > today or d < "2026-11-01":
            raise ValueError(f"event {eid}: bad date {d!r}")
        dt.date.fromisoformat(d)
        if e.get("cat") not in CATS or e.get("st") not in STATUSES:
            raise ValueError(f"event {eid}: bad cat/st")
        src = check_src(e.get("src"), f"event {eid}")
        if not src:
            raise ValueError(f"event {eid}: needs at least one source")
        ev = {"id": eid, "d": d}
        if e.get("t"):
            ev["t"] = bi(e["t"], f"event {eid} t")
        ev.update(cat=e["cat"], st=e["st"])
        if e.get("key"):
            ev["key"] = 1
        ev["title"] = bi(e.get("title"), f"event {eid} title")
        ev["text"] = bi(e.get("text"), f"event {eid} text")
        ev["src"] = src
        data["events"].append(ev)
        by_id[eid] = ev
        notes.append(f"new event {eid}")

    for u in patch.get("event_updates") or []:
        ev = by_id.get(u.get("id"))
        if not ev:
            raise ValueError(f"update for unknown event {u.get('id')!r}")
        if u.get("st"):
            if u["st"] not in STATUSES:
                raise ValueError(f"update {ev['id']}: bad st")
            ev["st"] = u["st"]
        if u.get("title"):
            ev["title"] = bi(u["title"], f"update {ev['id']} title")
        if u.get("text"):
            ev["text"] = bi(u["text"], f"update {ev['id']} text")
        if u.get("src_add"):
            ev["src"] = list(dict.fromkeys(ev["src"] + check_src(u["src_add"], f"update {ev['id']}")))
        notes.append(f"updated event {ev['id']}")

    if patch.get("status"):
        st = patch["status"]
        data["status"] = {"lvl": bi(st.get("lvl"), "status lvl"), "text": bi(st.get("text"), "status text")}
        notes.append("status")

    for f in patch.get("fixes") or []:
        data["fixes"].insert(0, {"d": today, "t": bi(f.get("t"), "fix text")})
        notes.append("correction")

    data["events"].sort(key=lambda e: e["d"])  # stable: keeps same-day order
    return notes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    today = dt.datetime.now(SGT).date().isoformat()
    data = json.loads(DATA.read_text(encoding="utf-8"))
    text = call_claude(build_prompt(data, today))
    patch = extract_json(text)
    print(json.dumps(patch, ensure_ascii=False, indent=1))

    if patch.get("no_change"):
        print("No new verified developments.", file=sys.stderr)
        notes = []
    else:
        notes = apply_patch(data, patch, today)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Tracker update {today}\n\n{patch.get('summary') or 'No change.'}\n\n")
            fh.writelines(f"- {n}\n" for n in notes)

    if not notes or args.dry_run:
        return 0
    data["updated"] = today
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {len(notes)} change(s): {', '.join(notes)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
