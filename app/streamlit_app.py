"""Interactive acquisition debt analysis."""

from dataclasses import replace
from math import isfinite
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from plotly.graph_objects import Figure

from debt_capacity.excel import workbook
from debt_capacity.models import load_case
from debt_capacity.report import Report, aud, ratio

st.set_page_config(page_title="Acquisition debt capacity", layout="wide")
sample = load_case(Path(__file__).resolve().parents[1] / "cases/sample_acquisition.yaml")
teal, navy, gold = "#007F76", "#31527C", "#B46A08"


def amount(label: str, value: float, signed: bool = False) -> float:
    return st.number_input(label, value=int(value), min_value=None if signed else 0, step=50_000)


def table(data: pd.DataFrame) -> None:
    """Format without changing the numeric source for plots and exports."""
    display = data.copy()
    for key in data:
        if key in ("Year", "Scenario", "Breaches"):
            continue
        money = key in (
            "Opening",
            "Interest",
            "Principal",
            "Debt service",
            "Closing",
            "EBITDA",
            "CFADS",
        )
        display[key] = data[key].map(aud if money else ratio)
    st.dataframe(display, hide_index=True, width="stretch")


def plot(chart: Figure) -> None:
    chart.update_layout(height=285, margin={"l": 0, "r": 10, "t": 30, "b": 0})
    st.plotly_chart(chart, width="stretch", config={"displayModeBar": False})


with st.sidebar:
    st.header("Acquisition · AUD")
    ebitda = amount("Adjusted EBITDA", sample.ebitda)
    ev = amount("Enterprise value", sample.enterprise_value)
    fees = amount("Fees", sample.fees)
    with st.expander("Annual cash flows"):
        capex = amount("Maintenance capex", sample.maintenance_capex)
        taxes = amount("Cash taxes", sample.cash_taxes)
        wc = amount("Working capital (+ inflow)", sample.working_capital, signed=True)
        st.caption("Forecast scales with adjusted EBITDA. The final year repeats.")
        forecast = [
            st.number_input(
                f"Year {i} EBITDA (% of adjusted)", value=round(v / sample.ebitda * 100, 2)
            )
            * ebitda
            / 100
            for i, v in enumerate(sample.forecast, 1)
        ]
    st.header("Debt terms")
    rate = st.number_input("Annual interest (%)", 0.0, value=sample.rate * 100, step=0.25)
    term = st.slider("Term (years)", 1, 15, sample.term)
    repayment = st.selectbox("Repayment", ["amortising", "bullet"], format_func=str.title)
    io = 0
    if repayment == "amortising" and term > 1:
        io = st.number_input("Interest-only years", 0, term - 1, 0)
    st.header("Covenants")
    leverage = st.number_input("Maximum leverage (x)", 0.01, value=sample.max_leverage, step=0.1)
    dscr = st.number_input("Minimum DSCR (x)", 0.01, value=sample.min_dscr, step=0.05)
    icr = st.number_input("Minimum ICR (x)", 0.01, value=sample.min_icr, step=0.1)
    with st.expander("Stress assumptions"):
        declines = [
            st.number_input(f"EBITDA decline {i} (%)", 0.0, 100.0, -s * 100)
            for i, s in enumerate(sample.stress_ebitda, 1)
        ]
        rise = st.number_input(
            "Rate rise (percentage points)", 0.0, value=sample.stress_rate * 100, step=0.25
        )

st.html("""<style>
.stMainBlockContainer {padding-top: 4rem; padding-bottom: 2rem;}
[data-testid="stMetricValue"] {font-size: clamp(1.1rem, 2vw, 2rem);}
</style>""")
with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Acquisition debt capacity")
    download = st.empty()
st.caption(f"{sample.name} · Annual repayments · AUD")
if not ebitda:
    st.error("Adjusted EBITDA must be positive.")
    st.stop()
case = replace(
    sample,
    ebitda=ebitda,
    forecast=forecast,
    maintenance_capex=capex,
    cash_taxes=taxes,
    working_capital=wc,
    enterprise_value=ev,
    fees=fees,
    rate=rate / 100,
    term=term,
    repayment=repayment,
    interest_only_years=io,
    max_leverage=leverage,
    min_dscr=dscr,
    min_icr=icr,
    stress_ebitda=[-v / 100 for v in declines],
    stress_rate=rise / 100,
)
report = Report(case)
for col, (label, value) in zip(
    st.columns(4),
    [
        ("Debt capacity", aud(report.debt)),
        ("Binding constraint", report.binding),
        ("Equity required", aud(report.equity)),
        ("Minimum DSCR", ratio(report.min_dscr)),
    ],
):
    col.metric(label, value, border=True)

if not report.debt:
    st.warning("Forecast cash flows cannot service positive debt under these terms.")
if report.equity < 0:
    st.info(
        "Debt capacity exceeds enterprise value plus fees. Negative equity shows excess capacity."
    )
download.download_button(
    "Download Excel",
    workbook(report),
    "debt_capacity.xlsx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    icon=":material/download:",
    type="primary",
)
left, right = st.columns(2)
with left:
    st.subheader("Capacity by constraint")
    limits = report.limits
    chart = px.bar(
        x=list(limits),
        y=[v if isfinite(v) else 0 for v in limits.values()],
        text=[aud(v) for v in limits.values()],
        labels={"x": "", "y": "AUD"},
    )
    chart.update_traces(
        marker_color=[teal if k in report.binding else navy for k in limits],
        textposition="outside",
        cliponaxis=False,
        textfont_size=13,
        hovertemplate="%{x} · %{text}<extra></extra>",
    )
    chart.update_layout(bargap=0.35)
    plot(chart)
with right:
    st.subheader("Outstanding balance")
    chart = px.line(
        x=list(range(term + 1)),
        y=[report.debt, *report.schedule["Closing"]],
        labels={"x": "Year", "y": "AUD"},
        markers=True,
        color_discrete_sequence=[teal],
    )
    chart.update_yaxes(rangemode="tozero")
    chart.update_xaxes(dtick=1)
    chart.update_traces(
        fill="tozeroy",
        fillcolor="rgba(0,127,118,0.08)",
        hovertemplate="Year %{x} · A$%{y:,.0f}<extra></extra>",
    )
    plot(chart)

schedule_tab, cover_tab, stress_tab = st.tabs(
    ["Repayment schedule", "Covenant headroom", "Stress tests"]
)
with schedule_tab:
    table(report.schedule)
with cover_tab:
    st.caption(
        "Leverage uses opening debt. Negative headroom indicates a breach. "
        "N/A indicates an undefined ratio, including years without interest or service."
    )
    table(report.covenants)
    margins = [k for k in report.covenants if k.endswith(" headroom")]
    chart = px.line(
        report.covenants.replace([np.inf, -np.inf], np.nan),
        x="Year",
        y=margins,
        markers=True,
        labels={"value": "Headroom (x)", "variable": ""},
        color_discrete_sequence=[teal, navy, gold],
    )
    chart.update_xaxes(dtick=1)
    chart.add_hline(y=0, line_dash="dot")
    plot(chart)
with stress_tab:
    st.caption(
        "Independent shocks on the same opening debt. Ratios and headroom show "
        "the lowest annual value over the term."
    )
    table(report.stress)
