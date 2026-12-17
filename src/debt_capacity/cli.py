"""Offline debt-capacity command."""

import argparse
from dataclasses import replace
from pathlib import Path

from .excel import workbook
from .models import load_case
from .report import Report, aud, ratio


def main() -> None:
    parser = argparse.ArgumentParser(prog="debt-capacity")
    size = parser.add_subparsers(required=True).add_parser("size")
    size.add_argument("--case", type=Path, required=True)
    size.add_argument("--out", type=Path)
    size.add_argument("--min-dscr", type=float)
    size.add_argument("--rate", type=float, help="Annual decimal rate")
    size.add_argument(
        "--stress-ebitda",
        type=float,
        action="append",
        help="Signed decimal shock, repeat for multiple cases",
    )
    args = parser.parse_args()
    try:
        overrides = {
            k: v for k, v in vars(args).items() if k not in ("case", "out") and v is not None
        }
        report = Report(replace(load_case(args.case), **overrides))
        print(report.case.name)
        for constraint, value in report.limits.items():
            print(f"{constraint}: {aud(value)}")
        print(f"Debt capacity: {aud(report.debt)} | Binding: {report.binding}")
        print(f"Equity required: {aud(report.equity)}")
        print("Minimum covenant headroom")
        for key in ("DSCR", "ICR", "Leverage"):
            print(f"{key}: {ratio(report.covenants[f'{key} headroom'].min())}")
        print(report.stress.to_string(index=False, float_format=ratio))
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_bytes(workbook(report))
            print(f"Saved {args.out}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
