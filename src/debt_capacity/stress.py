"""Reprice the original loan without resizing it."""

from dataclasses import replace

import pandas as pd

from .covenants import covenants
from .models import Case


def stress_tests(case: Case, debt: float) -> pd.DataFrame:
    """Show worst annual ratios and margins for independent shocks."""
    scenarios = [("Base", case)]
    for shock in case.stress_ebitda:
        forecast = [v * (1 + shock) for v in case.forecast]
        scenarios.append((f"EBITDA {shock:+.1%}", replace(case, forecast=forecast)))
    scenarios.append(
        (f"Rate +{case.stress_rate * 100:g} pp", replace(case, rate=case.rate + case.stress_rate))
    )
    rows = []
    for label, scenario in scenarios:
        table = covenants(scenario, debt)
        margins = {
            f"{k} headroom": table[f"{k} headroom"].min() for k in ("DSCR", "ICR", "Leverage")
        }
        breaches = [key.split()[0] for key, value in margins.items() if value < 0]
        rows.append(
            {
                "Scenario": label,
                "Min DSCR": table["DSCR"].min(),
                "Min ICR": table["ICR"].min(),
                **margins,
                "Breaches": ", ".join(breaches) or "None",
            }
        )
    return pd.DataFrame(rows)
