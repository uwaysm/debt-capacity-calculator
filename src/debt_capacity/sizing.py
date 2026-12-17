"""Size debt against acquisition leverage and every forecast year's coverage."""

from math import inf

from .models import Case
from .schedule import schedule


def capacity(case: Case) -> dict[str, float]:
    """Service and interest scale linearly with principal for each structure."""
    dscr = icr = inf
    for row in schedule(case, 1.0):
        if row.service:
            dscr = min(dscr, case.cfads(row.year) / case.min_dscr / row.service)
        if row.interest:
            icr = min(icr, case.earnings(row.year) / case.min_icr / row.interest)
    return {
        "Leverage": case.ebitda * case.max_leverage,
        "DSCR": max(0.0, dscr),
        "ICR": max(0.0, icr),
    }
