/**
 * Thin client for the Flask API in ../../../api.py. Mirrors the JSON
 * shapes returned by dcf_valuation() and the /api/dcf/sensitivity grid
 * endpoint exactly, so the rest of the app can work with typed data.
 */

const API_BASE_URL = "http://127.0.0.1:5000";

export interface DCFAssumptions {
  growth_rate: number;
  wacc: number;
  terminal_growth: number;
  projection_years: number;
}

export interface DCFResult {
  ticker: string;
  base_fcf: number;
  projected_fcfs: number[];
  discounted_fcfs: number[];
  terminal_value: number;
  discounted_terminal_value: number;
  enterprise_value: number;
  equity_value: number;
  total_debt: number;
  cash_and_equivalents: number;
  shares_outstanding: number;
  implied_share_price: number;
  current_price: number;
  upside_pct: number;
  assumptions: DCFAssumptions;
}

export interface SensitivityBasePoint {
  growth: number;
  wacc: number;
  price: number;
}

export interface SensitivityResult {
  ticker: string;
  growth_values: number[];
  wacc_values: number[];
  /** prices[i][j] corresponds to growth_values[i] and wacc_values[j]; null = economically invalid combo (wacc <= terminal_growth) */
  prices: (number | null)[][];
  base_point: SensitivityBasePoint;
  current_price: number;
}

export class ApiError extends Error {}

export interface DCFQuery {
  ticker: string;
  growth: number;
  wacc: number;
  terminalGrowth?: number;
  years?: number;
}

function buildQueryString(query: DCFQuery): string {
  const params = new URLSearchParams({
    ticker: query.ticker,
    growth: String(query.growth),
    wacc: String(query.wacc),
  });
  if (query.terminalGrowth !== undefined) {
    params.set("terminal_growth", String(query.terminalGrowth));
  }
  if (query.years !== undefined) {
    params.set("years", String(query.years));
  }
  return params.toString();
}

async function fetchJson<T>(url: string, signal: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  const data = await response.json();
  if (!response.ok) {
    throw new ApiError(data?.error ?? `Request failed with status ${response.status}`);
  }
  return data as T;
}

export function getDcf(query: DCFQuery, signal: AbortSignal): Promise<DCFResult> {
  return fetchJson<DCFResult>(`${API_BASE_URL}/api/dcf?${buildQueryString(query)}`, signal);
}

export function getSensitivity(
  query: DCFQuery,
  signal: AbortSignal
): Promise<SensitivityResult> {
  return fetchJson<SensitivityResult>(
    `${API_BASE_URL}/api/dcf/sensitivity?${buildQueryString(query)}`,
    signal
  );
}
