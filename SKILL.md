---
name: claimcheck
description: Build and maintain competitor battlecards and shareable comparison pages where every claim is backed by two public sources. Use when someone asks to make, audit, refresh or share a battlecard, a "vs" or comparison page, or to find out which lines on an old competitive card are out of date. Works for any company, product or industry.
---

# Claimcheck

Checks every competitor claim before it reaches a battlecard or a comparison page, keeps the documents current, and never changes what buyers see without a person confirming.

The engine is plain Python (no installs) in the `claimcheck/` folder next to this file. A team's own data (deals, cards, facts) lives in a separate project folder that is never committed to a public repo.

## The rules (never break these)

1. **Two sources.** A competitor claim goes on a shareable page only if two different public pages carry it, each with a verbatim quote found on the page. One source means hidden. No source means unproven.
2. **Absence is not evidence.** "The docs do not mention it" never produces "they lack it". A gap is stated only where the competitor's own page says so (not documented, beta, early access, add-on, separate product, waitlist).
3. **No private data in public output.** Buyer names, deal notes and internal links never appear in the shareable comparison or in any public repo. Deal reasons are written without names.
4. **Nothing changes silently.** When a source page changes, the claims that rest on it are held off the shareable page until a person confirms them. Never run `confirm` yourself.
5. **Drafts only.** Never send, post, publish or push anything unless the user asks for that exact step.
6. **House rules win.** Apply the user's banned phrases and wording rules. The engine's lint blocks them, and removes whole sentences from the user's own wording when they break a rule.

## Start a project

```
python3 -m claimcheck init ~/my-battlecards      # copies a working sample into a new, private folder
```

Run any command with `PYTHONPATH=<folder that contains the claimcheck package>`.

Ask the user for, and write into the project folder:

| Need | File | Notes |
|---|---|---|
| Their product name, competitors, banned phrases, public hosts of their own site | `config.json` | `own`, `competitors`, `lint.banned`, `own_public_hosts`, `theme` (name, logo, colours) |
| Competitor facts | `facts.json` | one fact per topic: competitor text, your text, sources with verbatim quotes, confidence |
| Deals (won, lost, open) | `deals.json` | from a Slack channel, CRM export or call notes. Names go only in `private` |
| Current battlecard lines | `card_current.json` | one line per row, with an id |
| Their own guide or comparison doc (optional) | exported JSON | `claimcheck/guide.py` learns the feature list, wording, pros and cons and buyer questions from it, so output matches their house style |

If the user has a guide or comparison page they like, read it first and copy its feature list and tone. Do not invent a feature list.

## Build the evidence

1. Pick the features to compare (from their guide, or ask).
2. For each competitor and feature, find two different public pages (docs, help centre, release notes, pricing, a partner listing). Quote a short exact fragment from each. Put them in `claims.json` form and run `claimcheck/verify.py`, which re-fetches each page and confirms the quote is really there.
3. Score: VERIFIED_2SRC, CONFLICT (two pages contradict the claim), SINGLE_SRC, UNPROVEN. Only VERIFIED and CONFLICT reach shareable output.
4. For each competitor row write a "how they differ" line: both cover it, we go further, or different strengths. A "we go further" line must contain a verbatim fragment of the competitor's cell or ours (`because_them` / `because_us`). The run fails if the fragment is not there.
5. Audit the old card: `claimcheck/audit.py` lists the closest checked facts for every line. Write a verdict per line: KEEP, UPDATE (with replacement wording) or HIDE (no evidence). Lines without a verdict show as NOT_REVIEWED.

## Produce the documents

```
python3 -m claimcheck <project>/config.json
```

Per competitor: an internal battlecard (deal record, why you win and lose, lead with, watch for, differences, old-card verdicts, do not say, questions) and a shareable comparison. With `design` set in config, both are also written as print-ready PDFs (needs Google Chrome for the PDF step).

Read `out/00-summary.md` before sharing anything: it lists competitors that show up in deals but have no checked facts, numbers that disagree across cards, rewritten wording, and any lint violation. Fix violations first.

## Keep it current

```
python3 -m claimcheck refresh <project>/config.json   # re-read all sources, flag real changes, hold affected claims, write out/recheck.md
python3 -m claimcheck status <project>/config.json    # what is waiting for a person
python3 -m claimcheck confirm <project>/config.json <key|competitor|all>   # only the user, after checking
```

`refresh` exits with code 3 when claims are waiting. Schedule it weekly (see `examples/weekly-refresh/`, or a scheduled task in the user's tool). After a refresh, summarise `out/recheck.md` for the user: which pages changed, what was added and removed, which claims are held. Then wait. When the user has checked a claim, they confirm it, and the next run restores it.

## Report back

State plainly what was and was not checked: how many claims are verified by two sources, how many are hidden, which pages could not be read (login or browser-only pages stay single-source), and what is waiting for a recheck. Do not say a competitor "lacks" something unless their own page says so.
