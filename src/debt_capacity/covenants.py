"""Headroom in turns. Positive values indicate spare capacity."""

from math import inf

import pandas as pd

from .models import Case
from .schedule import schedule


def headroom(margin: float) -> float:
    """Avoid a false breach at a floating-point boundary."""
    return 0.0 if abs(margin) < 1e-10 else margin


def covenants(case: Case, debt: float) -> pd.DataFrame:
    """Compare opening debt with annual earnings, including year one."""
    rows = []
    for p in schedule(case, debt):
        earnings = case.earnings(p.year)
        cfads = case.cfads(p.year)
        dscr = cfads / p.service if p.service else inf
        icr = earnings / p.interest if p.interest else inf
        leverage = p.opening / earnings if earnings > 0 else (inf if p.opening else 0)
        margins = {
            "DSCR": headroom(dscr - case.min_dscr),
            "ICR": headroom(icr - case.min_icr),
            "Leverage": headroom(case.max_leverage - leverage),
        }
        rows.append(
            {
                "Year": p.year,
                "EBITDA": earnings,
                "CFADS": cfads,
                "DSCR": dscr,
                "ICR": icr,
                "Leverage": leverage,
                **{f"{key} headroom": value for key, value in margins.items()},
                "Breaches": ", ".join(k for k, v in margins.items() if v < 0) or "None",
            }
        )
    return pd.DataFrame(rows)
