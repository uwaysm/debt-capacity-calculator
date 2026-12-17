"""Shared results for the command line, workbook and dashboard."""

from math import isclose, isfinite

import pandas as pd

from .covenants import covenants
from .models import Case
from .schedule import schedule
from .sizing import capacity
from .stress import stress_tests


def aud(value: float) -> str:
    if not isfinite(value):
        return "Unlimited"
    return f"A${value:,.0f}"


def ratio(value: float) -> str:
    return f"{value:.2f}x" if isfinite(value) else "N/A"


class Report:
    """Calculate all outputs from a single set of assumptions."""

    def __init__(self, case: Case) -> None:
        self.case = case
        self.limits = capacity(case)
        self.debt = min(self.limits.values())
        self.binding = ", ".join(
            k for k, v in self.limits.items() if isclose(v, self.debt, rel_tol=1e-12)
        )
        self.equity = case.enterprise_value + case.fees - self.debt
        self.schedule = pd.DataFrame(
            [
                {
                    "Year": p.year,
                    "Opening": p.opening,
                    "Interest": p.interest,
                    "Principal": p.principal,
                    "Debt service": p.service,
                    "Closing": p.closing,
                }
                for p in schedule(case, self.debt)
            ]
        )
        self.covenants = covenants(case, self.debt)
        self.stress = stress_tests(case, self.debt)
        self.min_dscr = self.covenants["DSCR"].min()
