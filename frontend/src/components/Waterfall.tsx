import type { DCFResult } from "../lib/api";
import { formatCompactUSD, formatPrice } from "../lib/format";
import { useReplayAnimation } from "../hooks/useReplayAnimation";
import "./Waterfall.css";

interface WaterfallProps {
  result: DCFResult | null;
  reducedMotion: boolean;
}

interface Step {
  label: string;
  from: number;
  to: number;
  kind: "total" | "increase" | "decrease";
}

export function Waterfall({ result, reducedMotion }: WaterfallProps) {
  const grown = useReplayAnimation(result, reducedMotion);

  if (!result) {
    return (
      <div className="waterfall-card">
        <h3>Enterprise Value → Implied Price</h3>
        <div className="chart-placeholder">Loading…</div>
      </div>
    );
  }

  const afterDebt = result.enterprise_value - result.total_debt;

  const steps: Step[] = [
    { label: "Enterprise Value", from: 0, to: result.enterprise_value, kind: "total" },
    { label: "− Total Debt", from: result.enterprise_value, to: afterDebt, kind: "decrease" },
    { label: "+ Cash & Equiv.", from: afterDebt, to: result.equity_value, kind: "increase" },
    { label: "Equity Value", from: 0, to: result.equity_value, kind: "total" },
  ];

  const scale = Math.max(
    result.enterprise_value,
    Math.abs(afterDebt),
    result.equity_value,
    1
  );

  return (
    <div className="waterfall-card">
      <h3>Enterprise Value → Implied Price</h3>
      <div className="waterfall-track">
        {steps.map((step, i) => {
          const lo = Math.min(step.from, step.to);
          const hi = Math.max(step.from, step.to);
          const bottomPct = grown ? (lo / scale) * 100 : 0;
          const heightPct = grown ? ((hi - lo) / scale) * 100 : 0;
          return (
            <div className="waterfall-column" key={step.label}>
              <div className="waterfall-value">{formatCompactUSD(step.to)}</div>
              <div className="waterfall-bar-slot">
                <div
                  className={`waterfall-bar waterfall-bar--${step.kind}`}
                  style={{
                    height: `${heightPct}%`,
                    bottom: `${bottomPct}%`,
                    transitionDelay: reducedMotion ? "0ms" : `${i * 150}ms`,
                  }}
                />
              </div>
              <div className="waterfall-label">{step.label}</div>
            </div>
          );
        })}
      </div>

      <div
        className={`waterfall-division ${grown ? "is-visible" : ""}`}
        style={{ transitionDelay: reducedMotion ? "0ms" : `${steps.length * 150}ms` }}
      >
        <span>{formatCompactUSD(result.equity_value)}</span>
        <span className="division-operator">÷</span>
        <span>{result.shares_outstanding.toLocaleString()} shares</span>
        <span className="division-operator">=</span>
        <span className="division-result">{formatPrice(result.implied_share_price)}</span>
      </div>
    </div>
  );
}
