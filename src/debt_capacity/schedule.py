"""Annual, end-of-year debt service."""

from dataclasses import dataclass
from math import expm1, log1p

from .models import Case


@dataclass(frozen=True)
class Payment:
    year: int
    opening: float
    interest: float
    principal: float
    closing: float

    @property
    def service(self) -> float:
        return self.interest + self.principal


def annuity(principal: float, rate: float, years: int) -> float:
    """Level principal and interest payment, stable near zero rates."""
    if rate == 0:
        return principal / years
    return principal * rate / -expm1(-years * log1p(rate))


def schedule(case: Case, debt: float) -> list[Payment]:
    """Repay the exact residual in the final year."""
    balance = debt
    payment = annuity(debt, case.rate, case.term - case.interest_only_years)
    rows = []
    for year in range(1, case.term + 1):
        interest = balance * case.rate
        if year == case.term:
            principal = balance
        elif case.repayment == "bullet" or year <= case.interest_only_years:
            principal = 0.0
        else:
            principal = max(0.0, payment - interest)
        rows.append(Payment(year, balance, interest, principal, balance - principal))
        balance -= principal
    return rows
