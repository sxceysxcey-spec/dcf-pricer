"""
api.py

Flask JSON API wrapping the existing dcf_valuation() / fetch_financials()
logic (dcf.py / fetch.py are untouched) so a web frontend can drive the
same DCF model the CLI does.

Endpoints:
    GET /api/dcf?ticker=AAPL&growth=0.08&wacc=0.09
        Runs a single dcf_valuation() and returns it as JSON.

    GET /api/dcf/sensitivity?ticker=AAPL&growth=0.08&wacc=0.09
        Runs dcf_valuation() across an 11x11 grid of growth (+/-5%) and
        wacc (+/-3%) values centered on the given base, reusing one fetch
        of the ticker's financials for all 121 runs.

Financials are cached in memory per ticker for 1 hour, since a single
sensitivity grid needs the same fetched data 121 times and yfinance calls
are slow (network round trips) relative to the DCF math itself, which is
pure arithmetic.
"""

from __future__ import annotations

import time
from threading import Lock

from flask import Flask, jsonify, request
from flask_cors import CORS

from dcf import DCFError, dcf_valuation
from fetch import FetchError, fetch_financials

app = Flask(__name__)
# Restrict to local Vite dev server origins rather than wildcarding "*" -
# this API has no auth, so an open CORS policy would let any site read a
# visitor's browser-side requests to it.
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": ["http://localhost:5173", "http://127.0.0.1:5173"]
        }
    },
)

CACHE_TTL_SECONDS = 60 * 60  # 1 hour

_financials_cache: dict[str, tuple[float, dict]] = {}
_cache_lock = Lock()

# Sensitivity grid shape: 11 points each, spanning +/-5% growth and
# +/-3% wacc around the requested base values.
GROWTH_SPAN = 0.05
WACC_SPAN = 0.03
GRID_POINTS = 11
GRID_STEPS_PER_SIDE = (GRID_POINTS - 1) // 2  # 5


def get_cached_financials(ticker: str) -> dict:
    """
    Return fetch_financials(ticker), reusing a cached copy if it was
    fetched within the last CACHE_TTL_SECONDS. This is what lets the
    sensitivity endpoint run 121 DCF variations from a single network
    fetch instead of 121.
    """
    ticker = ticker.upper()
    now = time.time()

    with _cache_lock:
        cached = _financials_cache.get(ticker)
        if cached is not None:
            fetched_at, financials = cached
            if now - fetched_at < CACHE_TTL_SECONDS:
                return financials

    financials = fetch_financials(ticker)

    with _cache_lock:
        _financials_cache[ticker] = (now, financials)

    return financials


def _parse_query_args() -> tuple[str, float, float, float, int]:
    """
    Shared query-parameter parsing for both endpoints. Raises ValueError
    (caught by the route handlers) with a message safe to return to the
    client on bad input.
    """
    ticker = request.args.get("ticker", "").strip()
    if not ticker:
        raise ValueError("Query parameter 'ticker' is required.")

    def _float_arg(name: str, default: float | None = None) -> float:
        raw = request.args.get(name)
        if raw is None:
            if default is None:
                raise ValueError(f"Query parameter '{name}' is required.")
            return default
        try:
            return float(raw)
        except ValueError:
            raise ValueError(f"Query parameter '{name}' must be a number, got '{raw}'.")

    growth = _float_arg("growth")
    wacc = _float_arg("wacc")
    terminal_growth = _float_arg("terminal_growth", 0.025)
    years = int(_float_arg("years", 5))

    return ticker, growth, wacc, terminal_growth, years


@app.route("/api/dcf", methods=["GET"])
def get_dcf():
    try:
        ticker, growth, wacc, terminal_growth, years = _parse_query_args()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    try:
        financials = get_cached_financials(ticker)
    except FetchError as e:
        return jsonify({"error": str(e)}), 502

    try:
        result = dcf_valuation(
            financials,
            growth_rate=growth,
            wacc=wacc,
            terminal_growth=terminal_growth,
            projection_years=years,
        )
    except DCFError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify(result)


@app.route("/api/dcf/sensitivity", methods=["GET"])
def get_dcf_sensitivity():
    try:
        ticker, growth, wacc, terminal_growth, years = _parse_query_args()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    try:
        financials = get_cached_financials(ticker)
    except FetchError as e:
        return jsonify({"error": str(e)}), 502

    growth_step = GROWTH_SPAN / GRID_STEPS_PER_SIDE
    wacc_step = WACC_SPAN / GRID_STEPS_PER_SIDE
    growth_values = [
        growth + i * growth_step
        for i in range(-GRID_STEPS_PER_SIDE, GRID_STEPS_PER_SIDE + 1)
    ]
    wacc_values = [
        wacc + j * wacc_step
        for j in range(-GRID_STEPS_PER_SIDE, GRID_STEPS_PER_SIDE + 1)
    ]

    # prices[i][j] is the implied share price for growth_values[i] and
    # wacc_values[j]. Combinations where wacc <= terminal_growth are not
    # economically valid (see dcf.py) - those cells come back as null so
    # the frontend can render them as gaps rather than a fabricated price.
    prices: list[list[float | None]] = []
    for g in growth_values:
        row = []
        for w in wacc_values:
            try:
                cell = dcf_valuation(
                    financials,
                    growth_rate=g,
                    wacc=w,
                    terminal_growth=terminal_growth,
                    projection_years=years,
                )
                row.append(cell["implied_share_price"])
            except DCFError:
                row.append(None)
        prices.append(row)

    try:
        base_result = dcf_valuation(
            financials,
            growth_rate=growth,
            wacc=wacc,
            terminal_growth=terminal_growth,
            projection_years=years,
        )
        base_point = {
            "growth": growth,
            "wacc": wacc,
            "price": base_result["implied_share_price"],
        }
    except DCFError as e:
        return jsonify({"error": str(e)}), 400

    return jsonify(
        {
            "ticker": financials["ticker"],
            "growth_values": growth_values,
            "wacc_values": wacc_values,
            "prices": prices,
            "base_point": base_point,
            "current_price": financials["current_price"],
        }
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
