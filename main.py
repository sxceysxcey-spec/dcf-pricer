"""
main.py

CLI entry point: fetch a ticker's financials, run the DCF, print a report.

Usage:
    python main.py AAPL --growth 0.08 --wacc 0.09
    python main.py MSFT --growth 0.06 --wacc 0.085 --terminal-growth 0.02 --years 7
"""

from __future__ import annotations

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from dcf import DCFError, dcf_valuation
from fetch import FetchError, fetch_financials

console = Console()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Value a stock using a Discounted Cash Flow (DCF) model."
    )
    parser.add_argument("ticker", help="Stock ticker, e.g. AAPL")
    parser.add_argument(
        "--growth",
        type=float,
        required=True,
        dest="growth_rate",
        help="Annual FCF growth rate during the explicit projection window, e.g. 0.08 for 8%%",
    )
    parser.add_argument(
        "--wacc",
        type=float,
        required=True,
        help="Weighted Average Cost of Capital (discount rate), e.g. 0.09 for 9%%",
    )
    parser.add_argument(
        "--terminal-growth",
        type=float,
        default=0.025,
        dest="terminal_growth",
        help="Perpetual growth rate assumed after the projection window (default: 0.025)",
    )
    parser.add_argument(
        "--years",
        type=int,
        default=5,
        dest="projection_years",
        help="Number of explicit projection years (default: 5)",
    )
    return parser.parse_args()


def render_report(result: dict) -> None:
    console.print()
    console.print(Panel.fit(f"[bold]DCF Valuation: {result['ticker']}[/bold]", style="cyan"))

    a = result["assumptions"]
    console.print(
        f"Assumptions: growth={a['growth_rate']:.2%}  wacc={a['wacc']:.2%}  "
        f"terminal_growth={a['terminal_growth']:.2%}  years={a['projection_years']}"
    )
    console.print(f"Base FCF (most recent year): [bold]${result['base_fcf']:,.0f}[/bold]\n")

    table = Table(title="Projected Free Cash Flow")
    table.add_column("Year", justify="right")
    table.add_column("Projected FCF", justify="right")
    table.add_column("Discounted (PV)", justify="right")
    for i, (proj, disc) in enumerate(
        zip(result["projected_fcfs"], result["discounted_fcfs"]), start=1
    ):
        table.add_row(str(i), f"${proj:,.0f}", f"${disc:,.0f}")
    console.print(table)

    console.print(f"\nTerminal Value (undiscounted): ${result['terminal_value']:,.0f}")
    console.print(
        f"Terminal Value (discounted to today): ${result['discounted_terminal_value']:,.0f}"
    )

    summary = Table(title="Valuation Summary")
    summary.add_column("Metric", justify="left")
    summary.add_column("Value", justify="right")
    summary.add_row("Enterprise Value", f"${result['enterprise_value']:,.0f}")
    summary.add_row("(-) Total Debt", f"${result['total_debt']:,.0f}")
    summary.add_row("(+) Cash & Equivalents", f"${result['cash_and_equivalents']:,.0f}")
    summary.add_row("Equity Value", f"${result['equity_value']:,.0f}")
    summary.add_row("Shares Outstanding", f"{result['shares_outstanding']:,.0f}")
    summary.add_row("Implied Share Price", f"${result['implied_share_price']:,.2f}")
    summary.add_row("Current Price", f"${result['current_price']:,.2f}")
    console.print(summary)

    upside = result["upside_pct"]
    style = "green" if upside >= 0 else "red"
    label = "Undervalued" if upside >= 0 else "Overvalued"
    console.print(
        Panel.fit(
            f"[bold {style}]{label}: {upside:+.1%} vs current price[/bold {style}]",
            style=style,
        )
    )


def main() -> None:
    args = parse_args()
    try:
        financials = fetch_financials(args.ticker)
        result = dcf_valuation(
            financials,
            growth_rate=args.growth_rate,
            wacc=args.wacc,
            terminal_growth=args.terminal_growth,
            projection_years=args.projection_years,
        )
    except (FetchError, DCFError) as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)

    render_report(result)


if __name__ == "__main__":
    main()
