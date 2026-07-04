import type { DCFResult } from "../lib/api";
import { formatCompactUSD } from "../lib/format";
import { useReplayAnimation } from "../hooks/useReplayAnimation";
import "./FCFBarChart.css";

interface FCFBarChartProps {
  result: DCFResult | null;
  reducedMotion: boolean;
}

export function FCFBarChart({ result, reducedMotion }: FCFBarChartProps) {
  const grown = useReplayAnimation(result, reducedMotion);

  if (!result) {
    return (
      <div className="fcf-card">
        <h3>Projected vs. Discounted FCF</h3>
        <div className="chart-placeholder">Loading…</div>
      </div>
    );
  }

  const max = Math.max(...result.projected_fcfs, 1);

  return (
    <div className="fcf-card">
      <h3>Projected vs. Discounted FCF</h3>
      <div className="fcf-track">
        {result.projected_fcfs.map((projected, i) => {
          const discounted = result.discounted_fcfs[i];
          const projectedPct = grown ? (projected / max) * 100 : 0;
          const discountedPct = grown ? (discounted / max) * 100 : 0;
          const delay = reducedMotion ? "0ms" : `${i * 120}ms`;
          return (
            <div className="fcf-column" key={i}>
              <div className="fcf-bar-slot">
                <div
                  className="fcf-bar fcf-bar--projected"
                  style={{ height: `${projectedPct}%`, transitionDelay: delay }}
                  title={`Projected: ${formatCompactUSD(projected)}`}
                />
                <div
                  className="fcf-bar fcf-bar--discounted"
                  style={{ height: `${discountedPct}%`, transitionDelay: delay }}
                  title={`Discounted (PV): ${formatCompactUSD(discounted)}`}
                />
              </div>
              <div className="fcf-year-label">Year {i + 1}</div>
            </div>
          );
        })}
      </div>
      <div className="fcf-legend">
        <span className="fcf-legend-item">
          <span className="fcf-swatch fcf-swatch--projected" /> Projected FCF
        </span>
        <span className="fcf-legend-item">
          <span className="fcf-swatch fcf-swatch--discounted" /> Discounted to present value
        </span>
      </div>
    </div>
  );
}
