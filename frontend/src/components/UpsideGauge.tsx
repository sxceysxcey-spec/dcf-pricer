import type { DCFResult } from "../lib/api";
import { formatPercent } from "../lib/format";
import { useReplayAnimation } from "../hooks/useReplayAnimation";
import "./UpsideGauge.css";

interface UpsideGaugeProps {
  result: DCFResult | null;
  reducedMotion: boolean;
}

// The needle sweeps a fixed +/-60% range; beyond that it pins to the end stop.
const GAUGE_RANGE = 0.6;

export function UpsideGauge({ result, reducedMotion }: UpsideGaugeProps) {
  const grown = useReplayAnimation(result, reducedMotion);

  if (!result) {
    return (
      <div className="gauge-card">
        <h3>Upside / Downside</h3>
        <div className="chart-placeholder">Loading…</div>
      </div>
    );
  }

  const clamped = Math.max(-GAUGE_RANGE, Math.min(GAUGE_RANGE, result.upside_pct));
  const angle = grown ? (clamped / GAUGE_RANGE) * 90 : -90;
  const isUndervalued = result.upside_pct >= 0;

  return (
    <div className="gauge-card">
      <h3>Upside / Downside</h3>
      <div className="gauge-wrapper">
        <div className="gauge-arc" />
        <div
          className="gauge-needle"
          style={{ transform: `translateX(-50%) rotate(${angle}deg)` }}
        />
        <div className="gauge-pivot" />
        <div className="gauge-scale-label gauge-scale-label--low">-{Math.round(GAUGE_RANGE * 100)}%</div>
        <div className="gauge-scale-label gauge-scale-label--high">+{Math.round(GAUGE_RANGE * 100)}%</div>
      </div>
      <div className={`gauge-readout ${isUndervalued ? "is-under" : "is-over"}`}>
        <span className="gauge-readout-value">{formatPercent(result.upside_pct)}</span>
        <span className="gauge-readout-label">{isUndervalued ? "Undervalued" : "Overvalued"}</span>
      </div>
    </div>
  );
}
