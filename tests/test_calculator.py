"""Independent checks of the annual model and its offline interfaces."""

import subprocess
from dataclasses import replace
from io import BytesIO
from itertools import pairwise
from math import inf
from pathlib import Path

import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from debt_capacity.covenants import covenants
from debt_capacity.excel import workbook
from debt_capacity.models import Case, load_case
from debt_capacity.report import Report
from debt_capacity.schedule import annuity, schedule
from debt_capacity.sizing import capacity

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "cases/sample_acquisition.yaml"


@pytest.fixture
def case() -> Case:
    return load_case(SAMPLE)


def test_sample(case: Case) -> None:
    assert case.cfads(1) == 1_500_000
    assert replace(case, working_capital=-100_000).cfads(1) == 1_400_000
    assert replace(case, working_capital=100_000).cfads(1) == 1_600_000
    assert replace(case, term=7).earnings(7) == 2_400_000
    report = Report(case)
    assert report.limits["Leverage"] == 5_000_000
    assert report.limits["ICR"] == 10_000_000
    assert report.debt == pytest.approx(1_500_000 / 1.35 * (1 - 1.08**-5) / 0.08)
    assert report.debt == pytest.approx(4_436_344.49, abs=0.01)
    assert report.binding == "DSCR"
    assert report.equity == pytest.approx(9_150_000 - report.debt)
    assert report.min_dscr == pytest.approx(1.35)
    assert report.covenants["Breaches"].eq("None").all()


@pytest.mark.parametrize(
    "changes",
    [
        {"rate": -0.01},
        {"rate": True},
        {"term": 0},
        {"term": 1.5},
        {"min_icr": 0},
        {"min_dscr": -1},
        {"max_leverage": 0},
        {"ebitda": 0},
        {"interest_only_years": 5},
        {"interest_only_years": -1},
        {"repayment": "other"},
        {"repayment": "bullet", "interest_only_years": 1},
        {"cash_taxes": -1},
        {"maintenance_capex": -1},
        {"fees": -1},
        {"enterprise_value": -1},
        {"working_capital": "unknown"},
        {"name": ""},
        {"forecast": []},
        {"forecast": [inf]},
        {"stress_rate": -1},
        {"stress_ebitda": [0.1]},
        {"stress_ebitda": [-1.1]},
        {"stress_ebitda": []},
    ],
)
def test_validation(case: Case, changes: dict) -> None:
    with pytest.raises(ValueError):
        replace(case, **changes)


@pytest.mark.parametrize("content", ["[1, 2]", "rate: [", "extra_key: 1"])
def test_invalid_yaml(tmp_path: Path, content: str) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(content)
    with pytest.raises(ValueError, match="Invalid case"):
        load_case(path)


def test_annuity() -> None:
    assert annuity(100_000, 0.05, 10) == pytest.approx(12_950.4575)
    assert annuity(100_000, 0, 10) == 10_000


@pytest.mark.parametrize("io", [0, 2, 4])
def test_amortisation(case: Case, io: int) -> None:
    terms = replace(case, interest_only_years=io)
    rows = schedule(terms, 1_000_000)
    assert len(rows) == case.term
    assert all(p.principal == 0 and p.interest == 80_000 for p in rows[:io])
    expected = annuity(1_000_000, case.rate, case.term - io)
    assert all(p.service == pytest.approx(expected) for p in rows[io:])
    assert sum(p.principal for p in rows) == pytest.approx(1_000_000)
    assert rows[-1].closing == 0
    assert all(p.closing == q.opening for p, q in pairwise(rows))
    assert Report(terms).min_dscr == pytest.approx(terms.min_dscr)


def test_bullet(case: Case) -> None:
    terms = replace(case, repayment="bullet")
    rows = schedule(terms, 100)
    assert [p.principal for p in rows] == [0, 0, 0, 0, 100]
    assert rows[-1].service == 108
    assert rows[-1].closing == 0
    assert capacity(terms)["DSCR"] == pytest.approx(1_900_000 / 1.35 / 1.08)


def test_binding_and_forecast(case: Case) -> None:
    assert Report(replace(case, max_leverage=1)).binding == "Leverage"
    strict = Report(replace(case, min_icr=10))
    assert strict.binding == "ICR"
    assert strict.debt == pytest.approx(2_500_000)
    late_dip = replace(case, forecast=[2_000_000, 1_000_000], repayment="bullet")
    assert capacity(late_dip)["ICR"] == pytest.approx(5_000_000)
    assert capacity(late_dip)["DSCR"] == pytest.approx(500_000 / 1.35 / 1.08)


def test_zero_rate_and_no_capacity(case: Case) -> None:
    terms = replace(case, rate=0, interest_only_years=1)
    assert capacity(terms)["ICR"] == inf
    assert capacity(terms)["DSCR"] == pytest.approx(1_600_000 * 4 / 1.35)
    assert Report(replace(case, forecast=[-500_000])).debt == 0
    assert covenants(terms, 100).iloc[0]["DSCR"] == inf


def test_breaches(case: Case) -> None:
    row = covenants(case, 12_000_000).iloc[0]
    assert row["Leverage headroom"] == pytest.approx(-3.5)
    assert row["ICR headroom"] == pytest.approx(2_000_000 / 960_000 - 2.5)
    assert row["Breaches"] == "DSCR, ICR, Leverage"


def test_stress(case: Case) -> None:
    stress = Report(case).stress
    assert len(stress) == 4
    assert stress.iloc[0]["DSCR headroom"] == 0
    assert (stress["DSCR headroom"].iloc[1:] < 0).all()
    assert stress.iloc[2]["Min ICR"] == pytest.approx(stress.iloc[0]["Min ICR"] * 0.8)
    assert stress.iloc[3]["Min ICR"] == pytest.approx(stress.iloc[0]["Min ICR"] * 0.08 / 0.10)
    assert stress.iloc[2]["Min DSCR"] == pytest.approx(0.99)
    assert stress.iloc[3]["Min DSCR"] == pytest.approx(1.28172647)
    assert stress.iloc[2]["Breaches"] == "DSCR, Leverage"
    assert Report(replace(case, stress_ebitda=[-1])).stress.iloc[1]["Leverage headroom"] == -inf


def test_export(case: Case) -> None:
    report = Report(replace(case, name="=1+2"))
    book = load_workbook(BytesIO(workbook(report)))
    assert book.sheetnames == [
        "Summary",
        "Assumptions",
        "Capacity by constraint",
        "Repayment schedule",
        "Covenant headroom",
        "Stress tests",
    ]
    assert book["Summary"]["B2"].data_type == "s"
    assert book["Summary"]["B3"].value == pytest.approx(report.debt)
    assert "A$" in book["Summary"]["B3"].number_format
    assert "%" in book["Assumptions"]["B8"].number_format
    assert "x" in book["Covenant headroom"]["D2"].number_format
    assert book["Repayment schedule"]["F6"].value == 0
    assert book["Stress tests"].max_row == 5


def test_cli(tmp_path: Path) -> None:
    out = tmp_path / "exports" / "example.xlsx"
    result = subprocess.run(
        [
            "debt-capacity",
            "size",
            "--case",
            str(SAMPLE),
            "--min-dscr",
            "1.5",
            "--rate",
            "0.09",
            "--stress-ebitda",
            "-0.15",
            "--out",
            str(out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Binding: DSCR" in result.stdout
    assert "EBITDA -15.0%" in result.stdout
    book = load_workbook(out)
    assert book["Assumptions"]["B8"].value == 0.09
    assert book["Summary"]["B6"].value == pytest.approx(1.5)


def test_dashboard() -> None:
    app = AppTest.from_file(str(ROOT / "app/streamlit_app.py"), default_timeout=20).run()
    assert not app.exception
    assert app.metric[1].value == "DSCR"
    assert len(app.get("plotly_chart")) == 3
    before = app.metric[0].value
    app.selectbox[0].set_value("bullet").run()
    assert not app.exception
    assert app.metric[0].value != before


def test_tied_constraints(case: Case) -> None:
    report = Report(replace(case, max_leverage=1, min_icr=12.5))
    assert report.debt == pytest.approx(2_000_000)
    assert report.binding == "Leverage, ICR"


def test_no_interest_export(case: Case) -> None:
    report = Report(replace(case, rate=0, repayment="bullet"))
    assert report.debt == pytest.approx(1_900_000 / 1.35)
    book = load_workbook(BytesIO(workbook(report)))
    assert book["Capacity by constraint"]["B4"].value == "Unlimited"
    assert book["Covenant headroom"]["E2"].value == "N/A"
    assert book["Repayment schedule"]["C6"].value == 0


def test_invalid_override(tmp_path: Path) -> None:
    out = tmp_path / "invalid.xlsx"
    result = subprocess.run(
        ["debt-capacity", "size", "--case", str(SAMPLE), "--out", str(out), "--min-dscr", "0"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "min_dscr must be positive" in result.stderr
    assert not out.exists()
