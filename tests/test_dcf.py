"""
test_dcf.py

Verifies dcf_valuation() against a synthetic company whose numbers were
computed by hand (fixed FCF, zero explicit growth) so the test is checking
the discounting math itself, not just re-deriving the same formula the
implementation uses.

Synthetic company:
    operating_cash_flow = 150, capex = 50   -> base_fcf = 100
    growth_rate = 0.0   (FCF stays flat at 100 for all projection years)
    wacc = 0.10, terminal_growth = 0.02, projection_years = 5
    total_debt = 200, cash_and_equivalents = 50, shares_outstanding = 100
    current_price = 10.0

Hand computation:
    discounted_fcfs = [100 / 1.10^y for y in 1..5]
                     = [90.909..., 82.644..., 75.131..., 68.301..., 62.092...]
    sum(discounted_fcfs)          = 379.078676940845
    terminal_value = 100 * 1.02 / (0.10 - 0.02) = 1275.0
    discounted_terminal_value = 1275.0 / 1.10^5  = 791.674686900423
    enterprise_value = 379.078676940845 + 791.674686900423 = 1170.75336384127
    equity_value = 1170.75336384127 - 200 + 50   = 1020.75336384127
    implied_share_price = 1020.75336384127 / 100 = 10.2075336384127
    upside_pct = (10.2075336384127 - 10) / 10    = 0.0207533638412674
"""

import math

import pytest

from dcf import DCFError, dcf_valuation

SYNTHETIC_FINANCIALS = {
    "ticker": "SYNTH",
    "operating_cash_flow": 150.0,
    "capex": 50.0,
    "total_debt": 200.0,
    "cash_and_equivalents": 50.0,
    "shares_outstanding": 100.0,
    "current_price": 10.0,
}

EXPECTED_DISCOUNTED_FCFS = [
    90.9090909090909,
    82.6446280991735,
    75.1314800901578,
    68.3013455365071,
    62.0921323059155,
]
EXPECTED_TERMINAL_VALUE = 1275.0
EXPECTED_DISCOUNTED_TERMINAL_VALUE = 791.674686900423
EXPECTED_ENTERPRISE_VALUE = 1170.75336384127
EXPECTED_EQUITY_VALUE = 1020.75336384127
EXPECTED_IMPLIED_PRICE = 10.2075336384127
EXPECTED_UPSIDE_PCT = 0.0207533638412674


def test_dcf_matches_hand_calculated_synthetic_company():
    result = dcf_valuation(
        SYNTHETIC_FINANCIALS,
        growth_rate=0.0,
        wacc=0.10,
        terminal_growth=0.02,
        projection_years=5,
    )

    assert result["base_fcf"] == pytest.approx(100.0)
    assert result["projected_fcfs"] == pytest.approx([100.0] * 5)
    assert result["discounted_fcfs"] == pytest.approx(EXPECTED_DISCOUNTED_FCFS)
    assert result["terminal_value"] == pytest.approx(EXPECTED_TERMINAL_VALUE)
    assert result["discounted_terminal_value"] == pytest.approx(
        EXPECTED_DISCOUNTED_TERMINAL_VALUE
    )
    assert result["enterprise_value"] == pytest.approx(EXPECTED_ENTERPRISE_VALUE)
    assert result["equity_value"] == pytest.approx(EXPECTED_EQUITY_VALUE)
    assert result["implied_share_price"] == pytest.approx(EXPECTED_IMPLIED_PRICE)
    assert result["upside_pct"] == pytest.approx(EXPECTED_UPSIDE_PCT)


def test_wacc_must_exceed_terminal_growth():
    with pytest.raises(DCFError):
        dcf_valuation(
            SYNTHETIC_FINANCIALS,
            growth_rate=0.05,
            wacc=0.02,
            terminal_growth=0.02,
            projection_years=5,
        )

    with pytest.raises(DCFError):
        dcf_valuation(
            SYNTHETIC_FINANCIALS,
            growth_rate=0.05,
            wacc=0.01,
            terminal_growth=0.02,
            projection_years=5,
        )


def test_projection_years_must_be_positive():
    with pytest.raises(DCFError):
        dcf_valuation(
            SYNTHETIC_FINANCIALS,
            growth_rate=0.05,
            wacc=0.10,
            terminal_growth=0.02,
            projection_years=0,
        )


def test_terminal_value_dominates_total_valuation():
    """
    Sanity-check the financial intuition documented in dcf.py: the
    terminal value should make up the majority of enterprise value for a
    typical set of assumptions, since it captures an infinite stream of
    cash flows versus a handful of explicit years.
    """
    result = dcf_valuation(
        SYNTHETIC_FINANCIALS,
        growth_rate=0.0,
        wacc=0.10,
        terminal_growth=0.02,
        projection_years=5,
    )
    terminal_share = result["discounted_terminal_value"] / result["enterprise_value"]
    assert terminal_share > 0.5
    assert not math.isnan(terminal_share)
