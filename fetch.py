"""
fetch.py

Pulls the handful of financial data points a DCF model needs directly from
Yahoo Finance via yfinance, and normalizes them into a plain dict so
dcf.py never has to know about yfinance's statement row-naming quirks.
"""

from __future__ import annotations

import yfinance as yf


class FetchError(Exception):
    """Raised when required financial data can't be located for a ticker."""


def _first_available(frame, row_names):
    """
    yfinance renames statement rows across versions and sometimes omits
    them per ticker (e.g. 'Capital Expenditure' vs 'Capital Expenditures').
    Try each candidate name in order and return the most recent (first)
    column's value for whichever row is actually present.
    """
    if frame is None:
        return None
    for name in row_names:
        if name in frame.index:
            series = frame.loc[name].dropna()
            if not series.empty:
                return float(series.iloc[0])
    return None


def fetch_financials(ticker: str) -> dict:
    """
    Fetch the inputs a DCF model needs for `ticker`.

    Returns a dict:
        {
            "ticker": str,
            "operating_cash_flow": float,   # most recent fiscal year, USD
            "capex": float,                 # positive USD, capital spent
            "total_debt": float,            # USD
            "cash_and_equivalents": float,  # USD
            "shares_outstanding": float,
            "current_price": float,
        }

    Raises:
        FetchError: if a required field can't be located for this ticker
            (Yahoo Finance doesn't report every field for every company).
    """
    t = yf.Ticker(ticker)

    cash_flow = t.cashflow
    balance_sheet = t.balance_sheet

    operating_cash_flow = _first_available(
        cash_flow, ["Operating Cash Flow", "Total Cash From Operating Activities"]
    )
    capex_raw = _first_available(
        cash_flow, ["Capital Expenditure", "Capital Expenditures"]
    )

    total_debt = _first_available(balance_sheet, ["Total Debt"])
    if total_debt is None:
        # Some tickers don't report a rolled-up "Total Debt" line; fall
        # back to summing the current and long-term pieces.
        long_term = _first_available(balance_sheet, ["Long Term Debt"]) or 0.0
        current = _first_available(
            balance_sheet, ["Current Debt", "Short Long Term Debt"]
        ) or 0.0
        total_debt = long_term + current

    cash_and_equivalents = _first_available(
        balance_sheet,
        ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"],
    )

    fast_info = t.fast_info
    shares_outstanding = fast_info.get("shares") or t.info.get("sharesOutstanding")
    current_price = fast_info.get("lastPrice") or t.info.get("currentPrice")

    missing = [
        label
        for label, value in [
            ("operating cash flow", operating_cash_flow),
            ("capital expenditure", capex_raw),
            ("total debt", total_debt),
            ("cash and equivalents", cash_and_equivalents),
            ("shares outstanding", shares_outstanding),
            ("current price", current_price),
        ]
        if value is None
    ]
    if missing:
        raise FetchError(
            f"Could not find the following required data for '{ticker}': "
            f"{', '.join(missing)}. Yahoo Finance may not report all fields "
            f"for this ticker."
        )

    # yfinance reports CapEx as a cash *outflow* (negative). Normalize to a
    # positive "amount spent" so dcf.py can do FCF = OCF - capex directly.
    capex = abs(capex_raw)

    return {
        "ticker": ticker.upper(),
        "operating_cash_flow": operating_cash_flow,
        "capex": capex,
        "total_debt": total_debt,
        "cash_and_equivalents": cash_and_equivalents,
        "shares_outstanding": shares_outstanding,
        "current_price": current_price,
    }
