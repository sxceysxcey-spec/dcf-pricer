import { useEffect, useState } from "react";
import { Controls } from "./components/Controls";
import { DCFSurface } from "./components/DCFSurface";
import { Waterfall } from "./components/Waterfall";
import { FCFBarChart } from "./components/FCFBarChart";
import { UpsideGauge } from "./components/UpsideGauge";
import { useDebounce } from "./hooks/useDebounce";
import { usePrefersReducedMotion } from "./hooks/usePrefersReducedMotion";
import { ApiError, getDcf, getSensitivity, type DCFResult, type SensitivityResult } from "./lib/api";
import "./App.css";

const DEBOUNCE_MS = 300;

function App() {
  const [ticker, setTicker] = useState("AAPL");
  const [growth, setGrowth] = useState(0.08);
  const [wacc, setWacc] = useState(0.09);

  const [dcfResult, setDcfResult] = useState<DCFResult | null>(null);
  const [sensitivity, setSensitivity] = useState<SensitivityResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reducedMotion = usePrefersReducedMotion();

  // Debounce the combined query as a single key so a burst of ticker +
  // slider edits settles into exactly one fetch, 300ms after input stops.
  const queryKey = `${ticker.trim()}|${growth}|${wacc}`;
  const debouncedKey = useDebounce(queryKey, DEBOUNCE_MS);

  useEffect(() => {
    const [debouncedTicker, growthStr, waccStr] = debouncedKey.split("|");
    if (!debouncedTicker) {
      setDcfResult(null);
      setSensitivity(null);
      return;
    }

    const controller = new AbortController();
    const query = { ticker: debouncedTicker, growth: Number(growthStr), wacc: Number(waccStr) };

    setLoading(true);
    setError(null);

    Promise.all([getDcf(query, controller.signal), getSensitivity(query, controller.signal)])
      .then(([dcf, sens]) => {
        setDcfResult(dcf);
        setSensitivity(sens);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Couldn't reach the API. Is `python api.py` running on port 5000?"
        );
      })
      .finally(() => setLoading(false));

    return () => controller.abort();
  }, [debouncedKey]);

  return (
    <div className="app">
      <header className="app-header">
        <h1>DCF Pricer</h1>
        <p className="app-subtitle">Interactive discounted cash flow valuation</p>
      </header>

      <Controls
        ticker={ticker}
        onTickerChange={setTicker}
        growth={growth}
        onGrowthChange={setGrowth}
        wacc={wacc}
        onWaccChange={setWacc}
        loading={loading}
        error={error}
      />

      <main className="dashboard">
        <section className="panel surface-panel">
          <h2>{sensitivity ? `${sensitivity.ticker} Sensitivity Surface` : "Sensitivity Surface"}</h2>
          <DCFSurface
            sensitivity={sensitivity}
            sliderGrowth={growth}
            sliderWacc={wacc}
            liveImpliedPrice={dcfResult?.implied_share_price ?? null}
            reducedMotion={reducedMotion}
          />
        </section>

        <section className="panel">
          <Waterfall result={dcfResult} reducedMotion={reducedMotion} />
        </section>

        <section className="panel">
          <FCFBarChart result={dcfResult} reducedMotion={reducedMotion} />
        </section>

        <section className="panel">
          <UpsideGauge result={dcfResult} reducedMotion={reducedMotion} />
        </section>
      </main>
    </div>
  );
}

export default App;
