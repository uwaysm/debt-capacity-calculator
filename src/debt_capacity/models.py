"""Case inputs and annual cash flows, in AUD."""

from dataclasses import dataclass
from math import isfinite
from pathlib import Path

import yaml


def numeric(value: object) -> bool:
    return type(value) in (int, float) and isfinite(value)


@dataclass(frozen=True)
class Case:
    name: str
    ebitda: float
    forecast: list[float]
    maintenance_capex: float
    cash_taxes: float
    working_capital: float
    enterprise_value: float
    fees: float
    rate: float
    term: int
    repayment: str
    interest_only_years: int
    max_leverage: float
    min_dscr: float
    min_icr: float
    stress_ebitda: list[float]
    stress_rate: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Provide a business name.")
        if type(self.term) is not int or not 1 <= self.term <= 100:
            raise ValueError("Term must be between 1 and 100 whole years.")
        if self.repayment not in ("amortising", "bullet"):
            raise ValueError("Choose amortising or bullet repayment.")
        io = self.interest_only_years
        if type(io) is not int or not 0 <= io < self.term:
            raise ValueError("Interest-only years must be less than the term.")
        if self.repayment == "bullet" and io:
            raise ValueError("A bullet already defers all principal to maturity.")
        for key in ("forecast", "stress_ebitda"):
            values = getattr(self, key)
            if not isinstance(values, list) or not values or not all(map(numeric, values)):
                raise ValueError(f"{key} needs a non-empty list of numbers.")
        if any(not -1 <= change <= 0 for change in self.stress_ebitda):
            raise ValueError("EBITDA shocks must be between −100% and 0%.")
        for key in ("ebitda", "max_leverage", "min_dscr", "min_icr"):
            value = getattr(self, key)
            if not numeric(value) or value <= 0:
                raise ValueError(f"{key} must be positive.")
        for key in (
            "maintenance_capex",
            "cash_taxes",
            "enterprise_value",
            "fees",
            "rate",
            "stress_rate",
        ):
            value = getattr(self, key)
            if not numeric(value) or value < 0:
                raise ValueError(f"{key} must be non-negative.")
        if not numeric(self.working_capital):
            raise ValueError("Working capital must be a signed cash flow.")

    def earnings(self, year: int) -> float:
        """Carry the final forecast forward for longer terms."""
        return self.forecast[min(year, len(self.forecast)) - 1]

    def cfads(self, year: int) -> float:
        return self.earnings(year) - self.cash_taxes - self.maintenance_capex + self.working_capital


def load_case(path: Path) -> Case:
    """Read a single safe YAML mapping."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return Case(**data)
    except (yaml.YAMLError, TypeError) as exc:
        raise ValueError(f"Invalid case file: {exc}") from exc
