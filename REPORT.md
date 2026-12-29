# Did employers aim for the H-1B wage cutoffs?

## Summary
In March 2026 the H-1B lottery started giving more entries to offers at higher wage levels. We asked whether employers responded by placing offers
just above the cutoffs.

They did, on a small scale. Among offers that reach a level above the one the job requires, the share within 2% of the cutoff rose from 14.7% to 23.0%:
**+8.3 points, 95% interval 5.7 to 11.4**. That is about 1,800 extra filings (1,440 to 2,120), or 2.1% of the 84,991 lottery-type filings. Most of the wider
shift toward higher levels is what the lottery would produce with no change by employers.

## The rule
Under 8 CFR 214.2(h)(8)(iii)(A)(4), the level is the highest official wage level that the *offered salary* meets for the job code and area. Level I gets one
entry and level IV gets four. With several work sites, the lowest level counts. With a pay range, the bottom counts. The petition must match the
registration, so filings made after selection show the level that was used.

## Closest earlier work
- **Penn Wharton Budget Model** (February to August 2026) simulates the new lottery and the $100,000 fee on older registrations. Its
  [March brief](https://budgetmodel.wharton.upenn.edu/p/2026-03-04-how-strategic-reclassification-can-undercut-the-new-h-1b-lottery-design/) estimates how many registrations
  *could* gain by switching to a related job code, and says it does not predict what employers will do.
- **[Sarpong (2026)](https://github.com/petersarpong1157-cmyk/h1b-wage-weighted-selection)** reweights required wage levels in the same filings. It does not compare offers with cutoffs.
- **Pei** (Duke dissertation) studies pay set at the required wage. **Borjas** (NBER 34793) studies the H-1B wage gap.
- We found no other test of whether offers moved to the cutoffs after the rule.

## Data
Twenty quarterly Labor Department files (October 2021 to September 2026) and the official wage tables. We keep certified, full-time H-1B filings whose
reported required wage equals the official table within $1. In the key April-June 2026 file, 99.6% of filings that state a level pass. About one in ten filings states
no level, usually because it uses another wage source, and is left out.

Filings don't say who was in the lottery. Our stand-in is new employment, filed April to June, starting in September or October, not at a university. It gives 84,991
filings in 2026. One outside check supports it: 17.8% are at level I, and the reported official share of selected registrations is 17.7%.

## Method
Selection alone creates a step at each cutoff, so counting offers above the line proves nothing. But selection multiplies every offer in a level by the same
number. It can't change the share of a level's offers that sit next to the cutoff. That share is our main number. We compute it inside each pair of
required and reached levels, average with fixed weights, and compare 2026 with 2022-2025. Intervals resample whole employers.

We use only offers above their *required* level, because employers must pay the required level anyway and always cluster there.

**Simulation.** Known-answer worlds built from real 2025 offers. A pretend year with no change gives -0.5 points, the ordinary gap between 2025 and earlier years.

| World | Change in main number |
|---|---:|
| Nothing changes | -0.5 |
| Weighted lottery only | -0.6 |
| Lottery, and the fee removes low-wage filers | -0.5 |
| Lottery, and 5% raises for everyone | +1.5 |
| Lottery, and 2% of employers within reach move to the cutoff | +1.4 |
| Lottery, and 5% move | +4.3 |
| Lottery, and 10% move | +8.7 |

General raises can move the number a little, so the plan required at least 2 points to call it packing. The plan, code and tests were committed before 2026
outcomes were opened, after a rehearsal on 2025 gave the right answer of no packing.

## Results
**Packing is real by the rule we set.** The jump is almost all in the first 1% above the cutoff (8.0% to 17.1%). Every other distance looks like earlier years.

| Check | Change, points | 95% interval |
|---|---:|---:|
| **Lottery-type filings, 2026** | **+8.3** | **5.7 to 11.4** |
| Universities, likely exempt | -0.9 | -2.2 to 0.6 |
| Extensions | +0.2 | -1.0 to 1.5 |
| Changes of employer | +0.7 | -0.8 to 2.1 |
| Fake rule years 2022-2025 | -0.5 to +0.8 | all include zero |
| Fake cutoffs at 25%, 50%, 75% of a level | +0.2, -0.4, -1.2 | |
| Offers just below the next cutoff | -0.5 | -1.4 to 0.3 |

The last row is a miss. If employers raised pay to cross a line, offers just below should thin out. They fell, but not clearly.

**It holds under 15 other choices**, from +3.1 to +20.2 points, and every interval is above zero. The low end is employers seen both before and after (+3.1, 1.3 to 5.8). The high end counts
each employer once, because small employers did it most. Dropping round salaries gives +10.4. Holding employer and job mix fixed gives +9.1.

**The lottery explains most of the shift in levels.** Filings at level II or higher rose from 65.4% to 82.2%, or 16.8 points. Reweighting 2025 filings by the chance of
selection gives 12.3 of those points. The other 4.6 (3.1 to 6.2) mix employer choices, who applied and the fee. Four entries did not mean four times the chance:
registrations fell to 211,600, so we estimate that level IV was selected about 2.3 times as often as level I.

**No sign of unusual raises.** Within the same employer, job code, state and required level, with selection undone, pay rose 4.5%. It rose 4.1% to 5.1% in earlier years.
Average pay in lottery-type filings rose $17,700. The lottery accounts for about $7,800, and the rest includes ordinary growth.

## Added after seeing the result (exploratory)
- **Small employers drive it.** Employers with 1-2 filings: +25 points. With 3-24: +15. With 25 or more: +0.8 (-1.0 to 3.9).
- **Offers are exact.** The share within 0.1% of a cutoff rose from 1.2% to 8.5%.
- **They follow the current table.** Where cutoffs moved, 2026 offers cluster at the new cutoffs, not last year's.
- **Job codes shifted a little.** In the same employer, title and state, cutoffs were 0.9% lower (0.5 to 1.3) after a rise of up to 0.4% in earlier years.
- **Required levels rose slightly** in the same jobs. The main number can't see that route, so it may miss some of the response.
- **Pay ranges.** Offers near a cutoff were more often written as a range (23%, from 17%). Without ranges the change is +6.5.
- **Filed in March, mostly before results:** +1.8 (-2.1 to 4.7). Too few to say.

## Attacking our own result
| Objection | What we found |
|---|---|
| The lottery alone does this | It can't move a share inside a level. Simulation agrees |
| The fee changed who applied | Holding employer type, job family and worksite type fixed gives +9.1 |
| New small employers always cluster | In 2023-2025, employers with no filing the year before were at 15%, the same as others. In 2026: 40% |
| Employers relabeled the required level downward | In the same jobs required levels went up |
| Yearly table updates or round numbers | Old cutoffs show no cluster like the new ones. Dropping round salaries strengthens the result |
| Withdrawn filings | Adding them back gives +8.4 |

**What we can't fix**
1. **Raise or relabel of pay?** The salary is what the employer wrote. Some may have written the cutoff as the minimum for a job that pays more. Some may have cut an offer down to it. This is
   the weakest part. The missing dip just below the cutoff adds to the doubt.
2. The lottery sample is a proxy. Errors there most likely shrink the estimate.
3. The number selected for FY2027 is not public. With 100,000 to 135,000 selected, the lottery explains 13.5 to 11.2 of the 16.8 points.
4. The fee and the lottery started in the same season. We can hold the measured mix fixed, not unmeasured differences.
5. One year of data. Employers may do more, or less, once they know the odds.
6. Comparison groups are imperfect. Universities pay differently, extensions follow old contracts, and job changers face other rules.

## What it does not say
Raising pay to reach a level can be legal, and workers may gain from it. This study shows no wrongdoing, names no employers and takes no side on the policy.
A Labor Department rule (91 FR 82032) raises all four levels from February 9, 2027, so the next lottery will use different cutoffs.
