"""
dcf.py

Core Discounted Cash Flow (DCF) valuation logic.

A DCF says a business is worth the cash it will generate for its owners,
discounted back to today because a dollar received in year 5 is worth less
than a dollar in hand today (time value of money + risk). Everything below
builds toward one number: the price per share the *cash flows themselves*
justify, independent of whatever the market happens to be pricing the stock
at right now.
"""

from __future__ import annotations


class DCFError(Exception):
    """Raised when DCF inputs are invalid (e.g. a non-convergent terminal value)."""


def dcf_valuation(
    financials: dict,
    growth_rate: float,
    wacc: float,
    terminal_growth: float = 0.025,
    projection_years: int = 5,
) -> dict:
    """
    Value a company via a simple two-stage DCF: an explicit projection
    period at `growth_rate`, followed by a Gordon Growth terminal value
    assuming cash flows grow at `terminal_growth` forever after.

    Args:
        financials: dict produced by fetch.fetch_financials() containing
            operating_cash_flow, capex, total_debt, cash_and_equivalents,
            shares_outstanding, and current_price.
        growth_rate: annual FCF growth rate applied during the explicit
            projection window (flat rate; this MVP does not taper it down
            year over year the way a full model might).
        wacc: Weighted Average Cost of Capital, i.e. the discount rate.
            This is the blended return that debt and equity investors
            demand for the risk of funding this company; it's what
            converts *future* cash into *today's* dollars. A higher wacc
            means the market wants more compensation for risk, so future
            cash gets discounted harder and the valuation drops.
        terminal_growth: perpetual growth rate assumed after the
            projection window ends. This should roughly track long-run
            GDP/inflation (~2-3%) — no real company can out-grow the
            broader economy forever, so assuming otherwise overstates
            value indefinitely.
        projection_years: number of explicit years to project before
            collapsing everything afterward into the terminal value.

    Returns:
        A dict containing every intermediate figure, not just the final
        price, so the caller can show its work:
            {
                "ticker": str,
                "base_fcf": float,
                "projected_fcfs": [float, ...],
                "discounted_fcfs": [float, ...],
                "terminal_value": float,
                "discounted_terminal_value": float,
                "enterprise_value": float,
                "equity_value": float,
                "total_debt": float,
                "cash_and_equivalents": float,
                "shares_outstanding": float,
                "implied_share_price": float,
                "current_price": float,
                "upside_pct": float,
                "assumptions": {...},
            }

    Raises:
        DCFError: if wacc <= terminal_growth, or projection_years < 1.
    """
    if wacc <= terminal_growth:
        # The Gordon Growth formula divides by (wacc - terminal_growth).
        # At zero that's a division by zero; below zero the "perpetuity"
        # implies a company that grows faster than the rate used to
        # discount it, forever — which prices it at infinity. Either way
        # the inputs are economically incoherent, not just numerically
        # inconvenient, so this must be rejected rather than computed.
        raise DCFError(
            f"wacc ({wacc:.2%}) must exceed terminal_growth ({terminal_growth:.2%}). "
            "A company cannot out-grow its own discount rate forever - if it could, "
            "the terminal value would be infinite (or negative), which isn't a real "
            "valuation."
        )
    if projection_years < 1:
        raise DCFError("projection_years must be at least 1.")

    # Step 1: Free Cash Flow = cash generated from operations, minus what
    # the business must reinvest (CapEx) just to sustain or grow that
    # operation. Operating cash flow alone overstates what's available to
    # investors, because cash spent on new equipment, facilities, etc. is
    # not cash shareholders or debtholders can actually take out.
    base_fcf = financials["operating_cash_flow"] - financials["capex"]

    # Step 2 & 3: project FCF forward at a flat growth rate, then discount
    # each year back to present value. Later years are discounted more
    # heavily — (1 + wacc)^year grows with year — because cash further in
    # the future is both less certain to arrive and less valuable today.
    projected_fcfs = []
    discounted_fcfs = []
    fcf = base_fcf
    for year in range(1, projection_years + 1):
        fcf = fcf * (1 + growth_rate)
        projected_fcfs.append(fcf)
        discounted_fcfs.append(fcf / (1 + wacc) ** year)

    # Step 4: Terminal value captures ALL cash flows beyond the explicit
    # projection window as a single lump sum, assuming growth settles into
    # a stable, perpetual rate. This one number often dominates the total
    # valuation (frequently 60-80%+ of enterprise value) because a
    # "forever" stream of cash is large even after heavy discounting —
    # which is exactly why terminal_growth and wacc deserve more scrutiny
    # than the explicit-year growth assumptions: small changes to either
    # one swing the final price far more than tweaking near-term growth.
    final_year_fcf = projected_fcfs[-1]
    terminal_value = (
        final_year_fcf * (1 + terminal_growth) / (wacc - terminal_growth)
    )
    # The terminal value above is a value AS OF the end of the projection
    # window (year `projection_years`), not today — so it still needs to
    # be discounted back using the same number of years as the last
    # explicit cash flow.
    discounted_terminal_value = terminal_value / (1 + wacc) ** projection_years

    # Step 5: Enterprise Value = the value of the whole business, available
    # to both debt and equity holders combined = every discounted cash
    # flow the business will ever generate, explicit years plus terminal.
    enterprise_value = sum(discounted_fcfs) + discounted_terminal_value

    # Step 6: Equity Value = what's left for shareholders after debt
    # holders are repaid, plus cash on hand (which belongs to equity
    # holders — it could be paid out as a dividend or used to retire debt,
    # so it's added back rather than left inside the enterprise).
    equity_value = (
        enterprise_value - financials["total_debt"] + financials["cash_and_equivalents"]
    )

    # Step 7: Per-share value — the number actually comparable to a quoted
    # stock price.
    implied_share_price = equity_value / financials["shares_outstanding"]

    current_price = financials["current_price"]
    upside_pct = (implied_share_price - current_price) / current_price

    return {
        "ticker": financials.get("ticker"),
        "base_fcf": base_fcf,
        "projected_fcfs": projected_fcfs,
        "discounted_fcfs": discounted_fcfs,
        "terminal_value": terminal_value,
        "discounted_terminal_value": discounted_terminal_value,
        "enterprise_value": enterprise_value,
        "equity_value": equity_value,
        "total_debt": financials["total_debt"],
        "cash_and_equivalents": financials["cash_and_equivalents"],
        "shares_outstanding": financials["shares_outstanding"],
        "implied_share_price": implied_share_price,
        "current_price": current_price,
        "upside_pct": upside_pct,
        "assumptions": {
            "growth_rate": growth_rate,
            "wacc": wacc,
            "terminal_growth": terminal_growth,
            "projection_years": projection_years,
        },
    }
