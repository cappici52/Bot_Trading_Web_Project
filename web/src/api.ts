export interface Settings {
  usdt_capital: number
  usd_capital: number
  strategy: string
  signal_mode: 'technical' | 'hybrid'
  auto_trade: boolean
  allocation_pct: number
  max_exposure_pct: number
  max_drawdown_pct: number
  risk_per_trade_pct: number
  daily_loss_pct: number
  max_positions: number
  stop_loss_pct: number
  take_profit_pct: number
  trailing_stop_pct: number
  fee_bps: number
  spread_bps: number
  slippage_bps: number
  latency_ms: number
  refresh_interval_ms: number
}

export type TradePlan =
  | { action: 'WAIT'; reason: string }
  | { action: 'BUY' | 'HOLD' | 'SELL'; reason: string; quote_time: number; valid_for_ms: number;
      expires_at:number; net_at_stop:number; net_at_target:number;
      price_digits: number; entry: number; quantity: number; stop_loss: number; take_profit: number;
      trailing_stop: number | null; total?: number; sell_price?: number; sell_quantity?: number }

export interface Asset {
  research_only?:boolean
  plan_evidence?:{count:number;wins:number;losses:number;mean:number|null;ci:[number,number]|null;days:number}|null
  context?: {
    funding:{at:number;value:number}|null; interest:{at:number;value:number}|null
    risk:string; meeting:[string,string]|null; release:{url:string;title:string;published:number}|null
  } | null
  liquidity?: {
    valid_until:number; bid_depth:number; ask_depth:number; imbalance:number; spread_bps:number
    flow:{minute:number; buy:number; sell:number; delta:number; z:number|null; prior:number}|null
  } | null
  limits?: { step: number; minimum: number; maximum: number; tick: number; notional: number } | null
  symbol: string
  label: string
  category: string
  provider: string | null
  currency: string
  price: number | null
  status: string
  time: number | null
  quote: { bid: number; ask: number; bid_size: number; ask_size: number; venue: string; received_at: number } | null
  feed_state: string
  market_session: string
  data_age_ms: number | null
  last_candle: number | null
  entitlement: string
  signal: { action: string; regime: string; bars: number; time: number; indicators: Record<string, number>;
    entry_checks?:{rule:string;passed:boolean}[]
    timeframe?: string; model_version?: string; signal_reasons?: string[]; ml_score?: number | null } | null
  pending: { id?: number; side: string; reason: string; status?: string } | null
  trade_plan?: TradePlan | null
}

export interface Bar { time: number; open: number; high: number; low: number; close: number; volume: number }
export interface Account {
  currency: string
  cash: number
  available?: number
  equity: number | null
  high_water: number
  realized?: number
  drawdown_pct?: number | null
  risk_halted: number
}
export interface Position { symbol: string; entry: number; quantity: number; mark: number | null; unrealized: number | null }
export interface Fill {
  id: number
  symbol: string
  side: string
  time: number
  price: number
  quantity: number
  fee: number
  friction: number
  pnl: number | null
  reason: string
}
export interface State {
  research_assets?:Asset[]
  assets: Asset[]
  accounts: Account[]
  positions: Position[]
  fills: Fill[]
  orders?: PaperOrder[]
  settings: Settings
  halted: boolean
  execution_enabled: boolean
  bot_mode?: 'RUNNING' | 'PAUSED' | 'STOPPED'
  events?: { id: number; time: number; message: string; symbol: string | null }[]
}

export interface PaperOrder {
  id: number
  symbol: string
  side: string
  kind: string
  quantity: number
  remaining: number
  limit_price: number | null
  status: string
  terminal_reason: string | null
  created_at: number
}
export interface Metrics {
  net_return_pct: number
  max_drawdown_pct: number
  sharpe_per_bar: number | null
  costs: number
  fills: number
  ending_equity: number
  open_position: boolean
}
export interface Research {
  total_bars: number
  test_bars: number
  test_start: number
  end: number
  currency: string
  results: { strategy: string; earlier: Metrics; out_of_sample: Metrics; score: number }[]
}

export interface CurvePoint { time: number; equity: number; drawdown_pct: number }
export interface FoldMetrics {
  net_return_pct: number
  max_drawdown_pct: number
  sharpe: number | null
  costs: number
  trade_count: number
  expectancy: number | null
  profit_factor: number | null
  small_sample: boolean
  expectancy_interval: [number, number] | null
  time_in_market_pct: number
  turnover: number
  win_rate: number | null
  average_win: number | null
  average_loss: number | null
  fills: { time: number; side: string; price: number; quantity: number; fee: number; friction: number; reason: string }[]
  curve: CurvePoint[]
}
export interface WalkForwardReport {
  id: number
  symbol: string
  version: string
  timeframe: string
  currency: string
  holdout_start: number
  end: number
  total_bars: number
  interval_gaps: number
  results: { strategy: string; folds: { start: number; end: number; metrics: FoldMetrics }[]; final: FoldMetrics }[]
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    ...init,
    headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
    cache: 'no-store',
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail = Array.isArray(body.detail)
      ? body.detail.map((error: { loc: string[]; msg: string }) => `${error.loc.at(-1)}: ${error.msg}`).join('. ')
      : body.detail
    throw new Error(detail || `Request failed (${response.status})`)
  }
  return response.json() as Promise<T>
}

export const strategies: Record<string, string> = {
  regime: 'Market regime', trend: 'Trend following', momentum: 'Momentum', reversion: 'Mean reversion',
}
