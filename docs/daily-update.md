# Daily update instructions

These are the instructions the daily cloud task follows. Edit this file to change what it does; the task's own prompt only points here.

## Goal

Find developments that are new since `updated` in `data/events.json`, verify them, add them to `data/events.json`, and push to GitHub so the site redeploys. Accuracy matters far more than volume. If nothing new and verifiable happened, change nothing and push nothing.

## What to search

Since the `updated` date (include that day itself, since late-day events may be missing):

- US government: NSA, CISA, ONCD, NIST, White House; which algorithms or curves are named
- AI labs (Anthropic, OpenAI, Google) and the nine companies of the joint statement (Amazon, Anthropic, Apple, Cloudflare, Google, Meta, Microsoft, OpenAI, Oracle), including browser and certificate changes (e.g. Chrome and P-256)
- Other governments' cyber agencies (UK NCSC, Germany BSI, Singapore CSA, ...), central banks and financial regulators, banks, payment networks (Visa, Mastercard, SWIFT)
- Bitcoin and Ethereum developer responses (mailing lists, Ethereum Foundation blog, BIPs, EIPs), affected crypto systems (e.g. BN254, zk-SNARK apps)
- Named experts' public statements (category `voice`)
- Notable BTC/ETH market moves tied to the story (large daily moves, new lows or highs, record liquidations)

## Rules

- Only add events that happened and that you found in sources during this run. Never invent quotes, numbers, dates or URLs. Every URL must be one you actually opened or saw in search results.
- Prefer primary sources (official statements, company blogs, regulator sites, mailing lists, the person's own post) and open them. Mark a source as primary with `"primary": true`.
- Reliability tag `st`:
  - `ok`: an official or first-party text you read says it
  - `rep`: credible outlets report it, original not seen
  - `un`: rumor or a single weak source
  - `den`: the party involved denied it
- Do not duplicate events already in the file. If new information changes an existing event (a report is now confirmed, a figure was wrong), edit that event and add an entry at the top of `fixes`.
- Write `en` and `zh` as natural, plain, neutral prose. `zh` is a faithful translation in Simplified Chinese, not a summary. `text` is 1 to 4 sentences. Say where sources disagree.
- No investment advice, no price predictions, no speculation presented as fact.
- Dates are when the event happened, `YYYY-MM-DD`; use US Eastern dates for US events. Optional `t` is a short time label like `{"en": "14:00 ET", "zh": "14:00 ET"}`.
- `cat` is one of: `gov` (governments, agencies), `corp` (tech companies), `lab` (AI labs), `mkt` (markets), `dev` (developer communities), `fin` (banks, regulators, finance), `voice` (named experts), `rumor`.
- Set `"key": 1` only for events that materially change the picture. Never set `pin` (pins are tied to the price chart).
- Update `status` only if the overall situation changed (algorithms named, a practical attack shown, funds stolen).

## Data format (`data/events.json`)

```json
{
  "updated": "YYYY-MM-DD",
  "status": {"lvl": {"en": "...", "zh": "..."}, "text": {"en": "...", "zh": "..."}},
  "sources": {"shortkey": {"name": "Outlet", "url": "https://...", "primary": true}},
  "events": [
    {"id": "kebab-case-id", "d": "YYYY-MM-DD", "cat": "gov", "st": "rep", "key": 1,
     "title": {"en": "...", "zh": "..."}, "text": {"en": "...", "zh": "..."}, "src": ["shortkey"]}
  ],
  "fixes": [{"d": "YYYY-MM-DD", "t": {"en": "...", "zh": "..."}}]
}
```

- Add new events at the end of `events` in date order. Source keys are short lowercase letters/digits; reuse an existing key when the URL is already listed, otherwise add one key per article URL. A source `name` may be a plain string or `{"en": ..., "zh": ...}`.
- When anything changed, set `updated` to today's date in Singapore time (`TZ=Asia/Singapore date +%F`).
- Keep the file's existing formatting (JSON, one-space indent, UTF-8, non-ASCII characters unescaped).

## Publish

1. Run `python3 scripts/validate.py` and fix every problem it reports.
2. If `git diff --quiet` says nothing changed, stop: do not commit or push.
3. Commit with the message `Daily update YYYY-MM-DD` (Singapore date), with a short list of what was added or corrected in the body.
4. Push the commit to `main` (`git push origin HEAD:main`). If that push is refused, push the same commit to the branch `claude/daily-update` instead (`git push origin HEAD:claude/daily-update`, never force); a GitHub Action then moves `main` to it and deploys. Do not open a pull request.
   If both pushes fail, say so plainly at the top of the summary with the exact error, and still give the summary of what would have been added.
   If a news site cannot be opened because of the network, rely on search results from several outlets, tag the item `rep` at most, and say in the summary which sites were blocked.
5. Finish with a short summary in Chinese: what was added or corrected (titles), or one line saying there was nothing new.

Change nothing outside `data/events.json` unless an event makes visible text in `index.html` plainly wrong; in that case leave `index.html` alone and mention it in the summary instead.
