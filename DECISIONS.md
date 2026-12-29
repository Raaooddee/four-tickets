# Decision log

The project owner set the question, the traps to handle and the working rules. The choices below were made
by the AI assistant that did the work, on the owner's instruction to decide alone and record it.

## Before opening 2026 outcomes
1. **Go.** The rule text (90 FR 60864, 8 CFR 214.2(h)(8)(iii)(A)(4)) sets the level by the *salary*: the highest OEWS level the offered
   wage meets for the job code and area. LCAs carry the salary, job code, place and official wage, and a petition must
   match its registration. So LCAs filed after selection show the level that was used.
2. **What exists already.** Wharton Budget Model (February, April, August 2026) simulates selection using older registrations. Sarpong (2026, GitHub) reweights
   required levels in LCAs. TRAC (February 2026) reviews the rule. Pei (Duke dissertation) studies pay at the required wage. Borjas
   (NBER 34793) studies the H-1B wage gap. Several apps look up wage levels. We found no other test of packing at the cutoffs
   after the rule. That is a statement about our search, not a claim to be first.
3. **Main sample is filings received April to June** with a September or October start: after selection, before July wage tables.
4. **Main number is a share inside a level**, because selection cannot move it. A simple count above the cutoff would.
5. **Only offers above their required level** count in the main number. Offers at the required wage are packed by law.
6. **Only filings whose reported required wage equals the official table** are used. The match rate is above 99%.
7. **Universities are left out of the lottery group** and used as a comparison.
8. **County gap.** DOL left worksite county blank in most FY2025 Q4 and FY2026 Q1 rows. Filled from ZIP codes. The main window is
   not affected.
9. **2 points is the smallest change called packing**, set from a simulated 5% raise for everyone (about 1.5 points).
10. **Rehearsal.** With 2025 as a pretend rule year the verdict was "no meaningful packing" (-0.55 points). In the
    rehearsal the "all offers" version moved 6.5 points, so it was downgraded to descriptive before 2026 was opened.

## The 2026 run
11. The locked analysis ran once. Verdict under the plan: **packing** (+8.3 points, 5.7 to 11.4). Nothing in it was changed or rerun with new settings.
12. Main numbers come from `reports/results_2026.json` exactly as committed right after the run. The one-command rebuild gives the same file.

## After the result (exploratory)
13. Wrote `src/explore.py` to attack the result: employer size, new employers, exactness, pay ranges, relabeling, job codes, withdrawals, old tables.
14. The first old-table check was wrong: it only looked at offers already sorted by the new cutoffs, which hides old ones. Rewritten to compare
    both tables on the same offers. It did not affect the main number.
15. The test for thinning just below the cutoff did not reach significance. Reported as a miss, not dropped.
16. Lead with both halves: packing is real, and it is small next to the lottery's own effect.
17. The site offers two wage tables and warns that new cutoffs start February 9, 2027. It shows entries, never odds.
18. No employer names appear in results, and contact fields were never loaded.
