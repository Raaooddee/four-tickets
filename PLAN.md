# Plan, written before opening 2026 outcomes

Committed before any 2026 offer, wage level or cutoff comparison was computed. The git history shows the order.
Anything added after the 2026 run is labeled exploratory.

## Question
From March 2026 the H-1B lottery gives an offer 1, 2, 3 or 4 entries for reaching wage level I, II, III or IV.
Did employers set offers just above the cutoffs? How much of the change in wage levels is the lottery
picking higher levels, and how much is something else?

## What was already known when this was written
- Row counts, column names and blank rates of the 2026 files (checked to see if the project was possible).
- An existing public repo (Sarpong, 2026) reports *required* wage levels for October 2025 to June 2026: Level I fell
  from 36.4% to 31.0% of new positions, Level IV rose from 8.3% to 12.8%.
- USCIS, as reported by law firms: 211,600 registrations, 17.7% of selected registrations at Level I.
- Nothing about offers near cutoffs in 2026.

## Sample
Labor Condition Applications (LCAs): certified, H-1B, full time, required wage from the official OEWS table, and the
reported required wage equal to our matched table value within $1 (this passes for 99%+ of filings that state a level).

**Lottery-type filings** ("cap"): only new employment, received April to June, job starts in September or October of the
same year, employer not a university. LCAs do not say who is cap-subject. This is a proxy.

## Main number
Among filings whose offer reaches a level *above* the one the job requires, the share that sits within 2% above
that cutoff. Computed inside each (required level, reached level) pair, averaged with fixed 2022-2025 weights.
Main estimate = 2026 minus pooled 2022-2025. 95% interval from 4,000 bootstrap draws of whole employers.

Why this one:
- Weighted selection multiplies every offer in a level by the same number. It creates a step at the cutoff but cannot
  change the share *inside* a level, so selection alone gives zero. The simulation confirms it.
- The law only forces employers to pay their required level. Reaching a higher level is not forced.
- It was stable before the rule: 14.8%, 15.4%, 14.8%, 14.4% in 2022-2025.

## Decision rule
- **Packing**: change is at least +2.0 points, its interval is above zero, and it beats the change at likely
  cap-exempt employers (interval of the difference above zero).
- **No meaningful packing**: the whole interval is inside -2.0 to +2.0 points.
- **Inconclusive**: anything else.

Why 2 points: a 5% raise for everyone, with no targeting, moves the number by about 1.5 points in simulation, and
the largest fake-year change was 0.7. The simulation says that 2% of employers within reach moving up to the cutoff
gives about 1.9 points more than doing nothing.

## Second number
Split of the 2025 to 2026 change in the share of filings at Level II or higher into:
1. **Selection**: 2025 filings reweighted by the chance of selection at 1-4 entries. The number selected for FY2027 is
   not public, so we use the FY2026 number (120,141) over 211,600 registrations, and show 100,000 and 135,000.
2. **The rest**: pay, required levels, who applies, the $100,000 fee. Compared with usual year-to-year drift, which is
   large (up to 5 points). "The rest" is not proof of raises.

The same split is reported for mean pay, pay relative to the local Level I wage, required level, job codes, areas and
employer type.

## Checks fixed in advance
- Groups that should react less: cap-exempt universities (new hires, January to June), extensions, changes of employer.
- Fake rule years 2022-2025. Fake cutoffs at 25%, 50% and 75% of the way through each level.
- Offers just *below* the next cutoff: real moves up should thin them out; general raises should not.
- Same employer, job code, state and required level, before and after, with selection undone.
- 15 other versions of the main number (windows, samples, weights) in `specs()` in `src/analysis.py`.
- "All offers near a cutoff" including those at their required wage: descriptive only. It moved 6.5 points in the 2025
  rehearsal with no rule in place, so it cannot be used as evidence.

## One run
`src/analysis.py --target 2026` runs once. If a bug forces a rerun, the log says what changed and why, with both results.
