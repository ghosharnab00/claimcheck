# Method

## 1. Evidence

A fact has a topic, the competitor's behaviour in plain words, your own behaviour in plain words, a confidence number and sources. Each competitor source carries a label, a URL and an optional verbatim quote.

Confidence bands used in the sample and by the gate:
- 95: two different pages, quote found on each
- 90: two pages, one quote found, one checked by hand
- 70: one page
- 50: nothing that supports it

The gate for anything shareable defaults to 90. Change it in config (`gate`).

## 2. Verdicts on claims (`claimcheck/verify.py`)

- VERIFIED_2SRC: two different pages support the claim
- CONFLICT: two different pages contradict the claim (stale or wrong). The corrected wording is stored next to it
- SINGLE_SRC: one page. Hidden from shareable output
- UNPROVEN: no page. Hidden

Absence is not evidence. "The docs do not mention it" can never produce a verdict that a competitor lacks something.

## 3. Deal records (`claimcheck/winloss.py`)

Schema (one object per deal):

```
id, month (YYYY-MM), outcome (won | lost | open), size (bucket),
competitors: the vendors that beat you, or that you beat
also_evaluated: vendors in the process that did not decide it
reasons: [{text, themes[]}]     text is written without buyer names
liked: strengths buyers named in a lost deal
pains: [{competitor, text}]     what current buyers say about a rival
private: {name, ...}            never rendered, used only by the lint
```

Extraction rules when you turn Slack posts or call notes into this file:
1. Remove the buyer's name from `reasons`. Keep the name in `private`
2. Bucket deal sizes
3. Tag themes from the fixed list in `claimcheck/winloss.py`, or let `tag()` suggest them
4. Quote what the buyer said, not what the rep concluded

## 4. Card audit (`claimcheck/audit.py`)

`worksheet()` lists, for every current card line, the three checked facts with the most word overlap. A reviewer then writes a verdict per line: KEEP, UPDATE (with replacement wording), or HIDE (no evidence, do not use). `apply()` merges verdicts and marks any line without one as NOT_REVIEWED. `inconsistencies()` flags the same noun with different numbers across lines ("100+ integrations" next to "200+ connectors").

## 5. Output rules (`claimcheck/lint.py`)

- No em dashes
- Banned phrases (config `lint.banned`)
- Private strings, matched as whole words
- `own_text_drop_sentences` removes whole sentences from your own wording when they break a rule, and the run summary lists every removal

A lint violation is reported in `report.json` and `00-summary.md`. Fail your CI on a non-empty `lint` list.

## 6. Staleness watch (`claimcheck/watch.py`)

Config key `watch`: `{"cache": "cache", "store": "data/watch", "ignore": ["regex", ...]}`.

- Each run fetches every source page fresh and fingerprints its visible text after dropping noise lines (copyright, cookie notices, "last updated", relative times, number-only lines, plus your `ignore` patterns).
- Status per page: NEW (baseline), SAME, CHANGED, UNSTABLE (reads differently on every fetch, never flagged), UNREADABLE (never flagged).
- A difference must hold on a second fetch before it counts as CHANGED.
- A saved `quote` that is no longer on the page also counts as CHANGED.
- A CHANGED page adds its dependants to `recheck.json`: facts (confidence capped below the gate), comparison rows (hidden from the shareable page) and old card lines (marked in the battlecard).
- `confirm` clears items and accepts the page as it is, including quotes that no longer appear. Run again to rebuild.

## 7. What it does not do

- It does not decide positioning. Your angle and talking points are inputs
- It does not read pages behind a login
- It does not send anything. Outputs are files
