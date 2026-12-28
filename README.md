# Claimcheck

Check every claim before it reaches a battlecard or a comparison page.

Most battlecards go stale in weeks. Competitors change pricing and packaging, and the lines your reps repeat stop being right. Claimcheck takes four inputs and returns two documents:

Inputs
1. Competitor facts, each with a verbatim quote from two different public pages
2. Win and loss records (from a Slack channel, a CRM export, call notes)
3. Your current battlecard lines
4. Your house rules (banned phrases, names that must never appear)

Outputs, per competitor
1. An internal battlecard: deal record, why you win and lose, verified talking points, and a keep, fix or pull verdict on every line of the old card
2. A shareable comparison: only facts that passed the evidence gate, each linked to its source

## The rule that makes it trustworthy

A claim reaches the shareable page only if two different public pages carry the quote. One source means it is hidden, and the run summary says so. A competitor "lacks" something only if a source says so, never because a search came back empty.

## Run the sample

Pure Python 3, no installs.

```
python3 -m claimcheck sample/config.json
open sample/out/jira-battlecard.html
python3 -m unittest discover -s tests
```

The sample compares a fictional product (Acme PM) with Jira, Asana and Linear. The competitor facts are real, quotes checked against live vendor pages on 2026-12-27. Every deal and every Acme PM statement is invented.

What the sample shows:
- A stale card line ("100 automation rule runs") flagged UPDATE, with replacement wording and the two pages behind it
- An opinion with no source flagged HIDE
- Single-source prices kept off the shareable page
- Win and loss themes counted from deal records, with buyer names kept out of every output
- A lint pass that fails the run if a banned phrase, an em dash or a private name reaches an output

## Pipeline

| Stage | File | What it does |
|---|---|---|
| Verify | `claimcheck/verify.py` | Fetches each source page and confirms the quote is on it. Scores VERIFIED_2SRC, CONFLICT, SINGLE_SRC or UNPROVEN |
| Mine | `claimcheck/winloss.py` | Counts why you win and lose per competitor from structured deal records |
| Cover | `claimcheck/registry.py` | Lists competitors seen in deals against what you hold, and finds new names |
| Audit | `claimcheck/audit.py` | Matches old card lines to checked facts, applies verdicts, flags numbers that disagree across cards |
| Render | `claimcheck/render.py` | Builds the battlecard and the shareable comparison |
| Lint | `claimcheck/lint.py` | Blocks banned phrases and private strings. Removes banned sentences from your own wording |
| Learn | `claimcheck/guide.py` | Reads your own buyer's guide or comparison doc and learns the feature list, the wording, pros and cons and the questions you ask buyers, so output matches your house style |
| Watch | `claimcheck/net.py` | Hashes every source page. The next run reports CHANGED pages, so you know which facts to recheck |

Details, schemas and limits are in `docs/METHOD.md`.

## Use it on your own data

Copy `sample/` to a new folder and replace the JSON files. Keep real deal data, names and customer notes in a folder that is never committed (see `.gitignore`).

## Honest limits

- A vendor pricing page and a vendor help page are different pages but not fully independent. Where you can, add release notes, partner listings or review sites.
- Pages that need a login, or that only render in a browser, cannot be read. Those facts stay single-source.
- Matching old card lines to facts is a judgement. The engine proposes candidates. A person or an agent writes the verdict, and lines without a verdict show up as NOT_REVIEWED.
- Prices and limits move. Treat any figure as true on its check date only.

MIT licence.
