# Acquisition Debt Capacity Calculator

<!-- INLINE VIDEO URL -->

[![Preview of the Acquisition Debt Capacity Calculator dashboard](docs/media/demo-preview.gif)](docs/media/demo.mp4)

[▶ Watch the full demo with narration and captions (MP4, 1 min 13 sec)](docs/media/demo.mp4)

*See how much a buyer could borrow, how much of their own money they'd need and whether the business could still cover repayments if earnings fell.*

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-245777)
[![MIT licence](https://img.shields.io/badge/licence-MIT-00786e)](LICENSE)
[![Tests](https://github.com/uwaysm/debt-capacity-calculator/actions/workflows/tests.yml/badge.svg)](https://github.com/uwaysm/debt-capacity-calculator/actions/workflows/tests.yml)

## What it does

When a private equity firm or search fund buys a small business, the business usually has to repay the loan from the cash it earns. This calculator checks three rules a lender might set. How much can the buyer borrow against annual earnings? Can the business cover the interest? And after paying tax and keeping equipment in working order, does it have enough cash to make each repayment with room to spare?

The lowest of the three limits sets the loan size. The dashboard shows how much the buyer needs to contribute towards the purchase price and fees, then follows the loan year by year until it's paid off.

## Why it matters

- **Puts a figure on the funding gap.** In the sample deal, a lender might allow A$5 million based on earnings alone, but cash flow supports only about A$4.44 million.
- **Shows when the deal is most exposed.** See which year leaves the least room for earnings to fall before the business breaks a loan condition.
- **Helps compare loan offers.** Change the interest rate or repayment period to see how much the buyer would need to put in under each offer.
- **Easy to review.** A deal team or lender can check the assumptions, repayments and stress tests together in Excel.

## Screenshots

**The dashboard compares the three borrowing limits and shows how five equal annual payments bring the loan balance down to zero.**

![Dashboard showing a maximum loan of A$4,436,344, the buyer's A$4,713,656 contribution and a five-year repayment schedule](docs/img/dashboard.png)

**The business just meets the lender's cash requirement in year one and gains more room each year as earnings grow.**

![Five-year table and chart showing cash available per dollar of repayments rising from A$1.35 to A$1.71, with no loan conditions breached](docs/img/detail.png)

**A 10% fall in earnings or a rise in interest rates from 8% to 10% would take the business below the lender's cash requirement.**

![Stress test table showing that a 20% earnings fall also pushes debt above the lender's limit relative to earnings](docs/img/stress.png)

## Results at a glance

Figures from the bundled sample deal, **Riverton Freight Solutions Pty Ltd, a fictional Perth logistics business**. All amounts are in Australian dollars.

| | Sample deal |
| --- | ---: |
| Purchase price | A$9,000,000 |
| Total funding needed, including fees | A$9,150,000 |
| Annual earnings at purchase | A$2,000,000 |
| Cash available for repayments in year 1 | A$1,500,000 |
| Borrowing limit based on 2.5 times earnings | A$5,000,000 |
| Borrowing limit based on interest cover alone | A$10,000,000 |
| Maximum loan under all three rules | A$4,436,344 (limited by cash flow) |
| Buyer's own money | A$4,713,656 |
| Annual repayment including interest at 8% | A$1,111,111 |
| Loan balance after five years | A$0 |

In the demo, a 10% fall in earnings leaves the business with A$1.17 for every A$1 due in year one, below the lender's minimum of A$1.35.

*The sample business and all its figures are fictional and for demonstration only.*

## Key features

- **Adjust the deal.** Change the purchase price, fees, earnings forecast, cash expenses and loan terms.
- **Compare three borrowing limits.** See which sets the maximum loan and how much the buyer needs to contribute.
- **Choose how to repay.** Make equal annual payments, start with an interest-only period or repay the full amount borrowed at the end.
- **Track each loan condition.** The dashboard shows the margin for error each year, known as headroom, and flags any breaches.
- **Stress test the loan.** Check lower earnings and higher interest rates separately while keeping the original loan amount.
- **Download a formatted Excel workbook** with six sheets.
- **Works offline** with no accounts, API keys or paid services.

---

## For developers

### Quickstart

Use Python 3.11 or newer. Run these commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
debt-capacity size --case cases/sample_acquisition.yaml --out exports/debt_capacity.xlsx
streamlit run app/streamlit_app.py
```

### Command line

```bash
debt-capacity size --case cases/sample_acquisition.yaml --out exports/debt_capacity.xlsx
debt-capacity size --case cases/sample_acquisition.yaml --min-dscr 1.5 --rate 0.09 --stress-ebitda -0.20
```

The CLI prints each borrowing limit, the tightest constraint, debt capacity, equity required, minimum covenant headroom and stress test results. Add `--out` to save the workbook. The second example sets minimum debt service cover to 1.5 times, annual interest to 9% and the earnings decline to 20%. Repeat `--stress-ebitda` to test multiple declines.

### Case file

[`cases/sample_acquisition.yaml`](cases/sample_acquisition.yaml) sets the business name, adjusted earnings before interest, tax, depreciation and amortisation (EBITDA), annual EBITDA forecast, cash taxes, maintenance spending, working capital cash flow, enterprise value, fees, loan terms, lender limits and stress scenarios.

Enter amounts in Australian dollars and rates as decimals. The `forecast` list starts in year one. Its final value repeats if the loan term is longer. Set `repayment` to `amortising` or `bullet`. Only an amortising loan can have a separate `interest_only_years` period. Use negative values for earnings declines in `stress_ebitda` and a positive `stress_rate` for a rate rise (0.02 adds two percentage points).

### Modelling conventions

- Cash flow available for debt service (CFADS) = forecast EBITDA − cash taxes − maintenance capital expenditure + working capital cash flow. A cash inflow is positive and an investment is negative.
- The leverage limit at purchase is adjusted EBITDA × maximum leverage. Annual leverage uses opening debt divided by that year's forecast EBITDA.
- The debt service coverage ratio (DSCR) is CFADS divided by principal and interest due. The interest coverage ratio (ICR) is forecast EBITDA divided by interest due.
- The model scales a repayment schedule for A$1 of borrowing to find the largest loan each coverage test permits across all years. The lowest of those two limits and the leverage limit sets debt capacity.
- Payments fall at year end. Interest accrues on the opening balance. Amortising loans have equal annual payments after any interest-only period. Bullet loans repay all principal at maturity.
- Equity required = enterprise value + fees − debt capacity. A negative result indicates excess borrowing capacity.
- Negative headroom flags a breach. Stress tests keep the original loan amount and report the lowest annual ratios and headroom for each scenario.

### Excel export

The six sheets are Summary, Assumptions, Capacity by constraint, Repayment schedule, Covenant headroom and Stress tests.

### Project layout

```
src/debt_capacity/   models, sizing, schedule, covenants, stress, report, excel, cli
app/                 Streamlit dashboard
cases/               sample acquisition
scripts/             demo recorder and screenshot capture
tests/               pytest suite
```

### Tests and CI

```bash
pytest -q
```

47 offline tests cover case validation, borrowing limits, repayment schedules, covenant headroom, stress tests, the Excel workbook, the CLI, the dashboard and the demo. GitHub Actions runs them on Python 3.11 and 3.12 on pushes and pull requests.

### Demo video

`python scripts/record_demo.py` records the narrated walkthrough to `docs/media/demo.mp4` and `docs/media/demo-preview.gif` using Playwright, Chromium, Pillow, Piper and FFmpeg. Use `--voice` to supply a local Piper model (`.onnx`). `python scripts/capture_screenshots.py <app-url>` refreshes the screenshots from a running dashboard.

## Licence

[MIT licence](LICENSE) © 2026 Uways Minty · [Project on GitHub](https://github.com/uwaysm/debt-capacity-calculator)
