# Four Tickets: did employers aim for the H-1B wage cutoffs?

**Yes, some did, but it is a small part of the change.** In March 2026 the H-1B lottery began giving an offer one to four entries
based on its wage level. Offers sitting just above a cutoff jumped from 14.7% to 23.0% of offers that reach a higher level than the
job requires (**+8.3 points, 95% interval 5.7 to 11.4**). That is about 1,800 extra filings, or 2.1% of lottery-type filings. Most of the
bigger shift toward high wage levels is the lottery itself picking more of them.

![Offers just above the cutoff, 2026 against 2022 to 2025](reports/main_chart.png)

**[Live site with a salary checker](https://raaooddee.github.io/four-tickets/)** · [Report](REPORT.md) · [Plan written before the 2026 run](PLAN.md) · [Decision log](DECISIONS.md)

**Method.** We matched 2022-2026 Labor Department filings to official wage tables by job, area and year. A lottery that favors a whole level
lifts every offer in it equally, so it can't change how offers are spread *inside* a level. We measure only that spread, compare it with
the four years before, and resample whole employers for the interval. Simulation shows the lottery alone moves the number by about zero.

**Limits.** Filings show the pay an employer wrote down, not a paycheck, so we can't tell a raise from writing the cutoff as the minimum.
Filings are made after selection and don't say who was in the lottery, so our sample is a proxy. The number selected is not public.
This is not legal advice or anyone's chance of winning.

## Results

| Question | Answer |
|---|---|
| Were offers packed just above cutoffs? | Yes: +8.3 points (5.7 to 11.4), about 1,800 filings (1,440 to 2,120) |
| Did groups outside the lottery do the same? | No: universities -0.9, extensions +0.2, changes of employer +0.7; every interval includes zero |
| Did fake rule years or fake cutoffs show a jump? | No: fake years -0.5 to +0.8, fake cutoffs -1.2 to +0.2 |
| Filings at level II or higher | 65.4% to 82.2%. Lottery alone: +12.3 points (11.2 to 13.5 under other selection counts). Everything else: +4.6 |
| Did pay rise more than usual in the same job? | No: +4.5%, against +4.1% to +5.1% in earlier years |
| Who did it? (exploratory) | Employers with 1-2 filings: +25 points. With 25 or more: +0.8, not clearly different from zero |

## Run it

```bash
./run.sh
```

It downloads about 2 GB of official files, builds the DuckDB tables, runs the simulation, estimates and tests, and writes the site data.
It needs Python 3.12 or newer and about 4 GB of free disk. Workbooks are converted one at a time.

| Path | What it is |
|---|---|
| `sql/` | The pipeline: wage tables, filings and matching, samples |
| `src/estimate.py` | The main estimate and selection model |
| `src/simulate.py` | Known-answer worlds: lottery only, packing only, both, raises for all, fee |
| `src/analysis.py` | Everything fixed in the plan |
| `src/explore.py` | Checks added after seeing the result, labeled exploratory |
| `tests/` | Wage matching, selection formula, main estimate, interval coverage |
| `reports/handcheck.csv` | 25 random rows checked against the original workbooks: 25 match |

Data: [DOL disclosure files](https://www.dol.gov/agencies/eta/foreign-labor/performance) and [OFLC wage tables](https://flag.dol.gov/wage-data/wage-data-downloads).
Rule: [90 FR 60864](https://www.federalregister.gov/documents/2025/12/29/2025-23853/weighted-selection-process-for-registrants-and-petitioners-seeking-to-file-cap-subject-h-1b).
Built with AI help; the decision log says how.
