# Acquisition Debt Capacity Calculator

Sizes acquisition debt from leverage and DSCR/ICR covenants, with repayment schedules, covenant headroom and stress tests.

## Run with Python 3.11+

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
debt-capacity size --case cases/sample_acquisition.yaml --out exports/debt_capacity.xlsx
streamlit run app/streamlit_app.py
```
