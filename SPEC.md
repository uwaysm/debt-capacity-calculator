# SPEC.md: Acquisition Debt Capacity Calculator

## Purpose
Estimates how much debt an SME acquisition can support. It sizes debt from leverage limits and debt service covenants (DSCR and ICR), builds repayment schedules, shows covenant headroom over time, and runs stress tests on EBITDA declines and interest rate rises. It demonstrates acquisition financing and credit analysis.

Portfolio project by Uways Minty, aimed at search fund (ETA), private equity and boutique M&A analyst and intern roles.

## Stack
- Python 3.11+
- pandas, numpy
- PyYAML for case files
- openpyxl for Excel export
- Streamlit with Plotly
- pytest

## Repository layout
```
Pyproject.toml
.gitignore
README.md
LICENSE
AGENTS.md
SPEC.md
.github/workflows/tests.yml
Cases/sample_acquisition.yaml
Src/debt_capacity/
  __init__.py
  models.py
  sizing.py        # leverage, DSCR and ICR constraints
  schedule.py      # amortising, interest-only, bullet schedules
  covenants.py     # headroom over time
  stress.py        # stress tests
  excel.py
  cli.py
App/streamlit_app.py
Tests/
```

## Common engineering requirements
- `pyproject.toml`: package `debt_capacity`, Python >= 3.11, dependencies, `dev` extra with pytest, console script `debt-capacity`.
- `src/debt_capacity/`: package modules with type hints.
- `app/streamlit_app.py`: Streamlit UI.
- `.github/workflows/tests.yml`: on push and pull_request, Python 3.11 and 3.12 matrix, `pip install -e ".[dev]"`, `pytest`.
- `tests/`: pytest, fast, offline.
- `.gitignore` already ignores `.venv/`, caches, `exports/`.
- Minimal `README.md` already exists; keep it minimal.

## Sample data (fictional, AUD)
A fictional acquisition of a Perth logistics business, e.g. "Riverton Freight Solutions Pty Ltd": adjusted EBITDA A$2.0m, maintenance capex, cash taxes, EBITDA forecast for 5 years, purchase enterprise value A$9.0m. Debt terms: interest rate 8.0%, term 5–7 years, amortising or interest-only period then amortising, optional bullet. Constraints: maximum leverage 2.5x EBITDA, minimum DSCR 1.35x, minimum ICR 2.5x. Stress cases: EBITDA −10%, −20%, interest rate +2%.

All sample data must be clearly fictional and labelled as sample data.

## Functional requirements
1. **Cash flow available for debt service (CFADS).** EBITDA − cash taxes − maintenance capex ± working capital, configurable.
2. **Sizing by leverage.** Max debt = leverage multiple × EBITDA.
3. **Sizing by DSCR.** Maximum debt whose annual debt service keeps DSCR at or above the covenant (solve for principal given rate, term and amortisation type).
4. **Sizing by ICR.** Maximum debt where EBITDA / interest >= minimum ICR.
5. **Debt capacity.** The minimum of the constraints, and which constraint binds.
6. **Repayment schedules.** Amortising (P&I), interest-only periods, bullet; opening balance, interest, principal, closing balance per period (annual or monthly).
7. **Covenant headroom.** DSCR, ICR and leverage each year, headroom vs covenants, breach flags.
8. **Stress tests.** EBITDA downside and interest rate shocks: DSCR/ICR under stress, headroom, breaches.
9. **Sources and uses link.** Optional: equity needed = enterprise value + fees − debt capacity.

## Interfaces

### CLI (`debt-capacity`)
```bash
Debt-capacity size --case cases/sample_acquisition.yaml --out exports/debt_capacity.xlsx
Debt-capacity size --case cases/sample_acquisition.yaml --min-dscr 1.5 --rate 0.09 --stress-ebitda -0.20
```
Print debt capacity by each constraint, the binding constraint, and a covenant headroom summary.

### Streamlit UI (`app/streamlit_app.py`)
- Sidebar: EBITDA, CFADS adjustments, rate, term, amortisation type, leverage, DSCR and ICR covenants, stress assumptions.
- KPI cards: debt capacity, binding constraint, equity required, minimum DSCR.
- Capacity by constraint bar chart.
- Repayment schedule table and balance chart.
- Covenant headroom table and chart.
- Stress test table.
- Excel download.
- Works offline.

### Excel export
Sheets: Summary, Assumptions, Capacity by constraint, Repayment schedule, Covenant headroom, Stress tests. Formatted headers, AUD formats, percentages, ratios like "1.35x".

## Tests (pytest)
- Annuity payment formula against known values.
- DSCR-based and ICR-based sizing.
- Binding constraint selection.
- Schedule balances reach zero (or bullet) at maturity.
- Interest-only period handling.
- Covenant headroom and breach flags.
- Stress tests reduce headroom as expected.
- Excel export sheets.
- CLI smoke test.

Tests must be fast and need no network.

## Acceptance criteria
- `pip install -e ".[dev]"` works and `pytest -q` passes.
- The CLI and Streamlit UI run offline on the sample data.
- - Debt capacity is the minimum across leverage, DSCR and ICR constraints, with the binding constraint identified.
- Excel export includes schedule, headroom and stress tests.
- CI workflow passes on GitHub Actions.
- No secrets, emails, phone numbers or 0X Technologies figures anywhere.
