# dcf-pricer

A small, from-scratch Discounted Cash Flow (DCF) valuation tool. Give it a
ticker and a couple of assumptions, and it fetches the company's real
financials, runs a two-stage DCF, and prints every intermediate step so
you can see how the final "implied share price" was actually derived.

## How a DCF works, briefly

1. Take the company's most recent **Free Cash Flow** (cash from operations,
   minus the capital it had to reinvest — CapEx).
2. **Project** that FCF forward for a handful of years at an assumed growth
   rate.
3. **Discount** each projected year back to today's dollars using the
   **WACC** (the return investors demand for the risk of funding this
   company) — money further in the future is worth less today.
4. Everything beyond the explicit projection window is collapsed into a
   single **terminal value**, assuming growth settles into a slow,
   perpetual rate (the Gordon Growth model).
5. Sum the discounted cash flows and discounted terminal value to get
   **Enterprise Value** — the value of the whole business.
6. Subtract debt, add cash, to get **Equity Value** — what's left for
   shareholders.
7. Divide by shares outstanding to get the **implied share price**, which
   you can compare against what the stock actually trades for today.

## Project structure

```
dcf-pricer/
  fetch.py     - pulls financial data for a ticker via yfinance
  dcf.py       - the DCF valuation logic (dcf_valuation())
  main.py      - CLI entry point
  api.py       - Flask JSON API wrapping dcf.py/fetch.py for the web UI
  requirements.txt
  tests/
    test_dcf.py - unit test against a hand-calculated synthetic company
  frontend/     - Vite + React + TypeScript web UI (3D sensitivity surface,
                  waterfall/FCF/gauge charts) - see frontend/README below
```

## Setup

```bash
python -m venv venv
source venv/bin/activate      # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

## CLI usage

```bash
python main.py AAPL --growth 0.08 --wacc 0.09
python main.py MSFT --growth 0.06 --wacc 0.085 --terminal-growth 0.02 --years 7
```

### Arguments

| Flag                 | Required | Default | Meaning                                                        |
|----------------------|----------|---------|------------------------------------------------------------------|
| `ticker`              | yes      | -       | Stock ticker, e.g. `AAPL`                                        |
| `--growth`            | yes      | -       | Annual FCF growth rate during the explicit projection window      |
| `--wacc`              | yes      | -       | Discount rate (Weighted Average Cost of Capital)                 |
| `--terminal-growth`   | no       | `0.025` | Perpetual growth rate assumed after the projection window        |
| `--years`             | no       | `5`     | Number of explicit projection years                               |

`wacc` must be strictly greater than `terminal_growth`, or the tool raises
a clear error — see `dcf.py` for why.

## Web interface

An interactive web UI is available on top of the same `dcf.py`/`fetch.py`
logic: a 3D growth-vs-WACC-vs-price sensitivity surface, an animated
Enterprise Value → Implied Price waterfall, a projected-vs-discounted FCF
bar chart, and an upside/downside gauge.

**Terminal 1 — backend API** (from `dcf-pricer/`, with the venv active):

```bash
pip install -r requirements.txt   # picks up flask + flask-cors
python api.py
```

Runs on `http://127.0.0.1:5000`. Financials for a ticker are cached in
memory for 1 hour so the sensitivity grid (121 DCF runs across an
11x11 growth x WACC grid) only fetches from Yahoo Finance once per
ticker per hour.

**Terminal 2 — frontend** (from `dcf-pricer/frontend/`, first time only
run `npm install`):

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Enter a ticker and drag the growth/WACC
sliders — changes are debounced 300ms before hitting the API, so the
3D surface, marker, and charts glide to their new values instead of
jumping on every keystroke.

Respects `prefers-reduced-motion`: with it enabled, bars and the gauge
needle render directly at their final state instead of animating, and
the 3D marker snaps to position instead of gliding.

## Running tests

```bash
pytest
```

The test suite checks `dcf_valuation()` against a synthetic company with a
flat (zero-growth) FCF stream, where every intermediate number was
computed by hand rather than re-derived from the same code under test.

## Caveats

This is an MVP. It uses flat growth rates (no declining growth curve
toward maturity), a single-stage Gordon Growth terminal value, and relies
on whatever Yahoo Finance reports via `yfinance` — some tickers may be
missing fields (e.g. non-US listings), which will raise a `FetchError`
with the specific missing data called out.
