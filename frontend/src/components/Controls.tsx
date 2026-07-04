import "./Controls.css";

interface ControlsProps {
  ticker: string;
  onTickerChange: (value: string) => void;
  growth: number;
  onGrowthChange: (value: number) => void;
  wacc: number;
  onWaccChange: (value: number) => void;
  loading: boolean;
  error: string | null;
}

export function Controls({
  ticker,
  onTickerChange,
  growth,
  onGrowthChange,
  wacc,
  onWaccChange,
  loading,
  error,
}: ControlsProps) {
  return (
    <div className="controls">
      <div className="controls-row">
        <label className="control-field ticker-field">
          <span className="control-label">Ticker</span>
          <input
            type="text"
            value={ticker}
            onChange={(e) => onTickerChange(e.target.value.toUpperCase())}
            placeholder="AAPL"
            maxLength={10}
            spellCheck={false}
            autoComplete="off"
          />
        </label>

        <label className="control-field">
          <span className="control-label">
            Growth rate <strong>{(growth * 100).toFixed(1)}%</strong>
          </span>
          <input
            type="range"
            min={-0.1}
            max={0.4}
            step={0.005}
            value={growth}
            onChange={(e) => onGrowthChange(Number(e.target.value))}
          />
        </label>

        <label className="control-field">
          <span className="control-label">
            WACC <strong>{(wacc * 100).toFixed(1)}%</strong>
          </span>
          <input
            type="range"
            min={0.03}
            max={0.2}
            step={0.005}
            value={wacc}
            onChange={(e) => onWaccChange(Number(e.target.value))}
          />
        </label>

        <div className={`status-pill ${loading ? "is-loading" : ""} ${error ? "is-error" : ""}`}>
          {error ? "Error" : loading ? "Updating…" : "Live"}
        </div>
      </div>

      {error && <div className="controls-error">{error}</div>}
    </div>
  );
}
