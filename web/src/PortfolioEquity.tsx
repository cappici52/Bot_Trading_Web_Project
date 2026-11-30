import { useEffect, useState } from 'react'
import { api, type CurvePoint, type State } from './api'
import { useLocale } from './locale'
import { ResearchCurve } from './ResearchCurve'

export function PortfolioEquity({ state }: { state: State }) {
  const { t, format, error: translateError } = useLocale()
  const [currency, setCurrency] = useState('USDT')
  const [metric, setMetric] = useState<'equity' | 'drawdown_pct'>('equity')
  const [result, setResult] = useState<{ currency: string; points: CurvePoint[] } | null>(null)
  const [error, setError] = useState('')
  const current = state.accounts.find(account => account.currency === currency)
  const holdings = state.positions.filter(position => state.assets.find(asset => asset.symbol === position.symbol)?.currency === currency)
  const unresolved = holdings.some(position => position.unrealized === null)
  const unrealized = unresolved ? null : holdings.reduce((sum, position) => sum + (position.unrealized ?? 0), 0)

  useEffect(() => {
    const controller = new AbortController()
    let timer: number
    async function load() {
      try {
        const points = await api<CurvePoint[]>(`/paper/equity?currency=${encodeURIComponent(currency)}`, { signal: controller.signal })
        if (!controller.signal.aborted) {
          setResult({ currency, points })
          setError('')
        }
      } catch (cause) {
        if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'Local request failed.')
      } finally {
        if (!controller.signal.aborted) timer = window.setTimeout(load, 60_000)
      }
    }
    void load()
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [currency])

  return <section className="panel">
    <div className="panel-heading"><h2>{t('Portfolio performance')}</h2></div>
    <div className="panel-pad grid grid-cols-1 gap-3">
      <div className="form-grid">
        <label className="field">{t('Currency')}
          <select value={currency} onChange={event => setCurrency(event.target.value)}>
            {state.accounts.map(account => <option key={account.currency}>{account.currency}</option>)}
          </select>
        </label>
        <label className="field">{t('Chart')}
          <select value={metric} onChange={event => setMetric(event.target.value as typeof metric)}>
            <option value="equity">{t('Equity curve')}</option><option value="drawdown_pct">{t('Drawdown curve')}</option>
          </select>
        </label>
      </div>
      <dl className="chart-caption feed-details">
        <div><dt>{t('Realized P&L')}</dt><dd>{format(current?.realized)} {currency}</dd></div>
        <div><dt>{t('Unrealized P&L')}</dt><dd>{format(unrealized)} {currency}</dd></div>
        <div><dt>{t('Drawdown')}</dt><dd>{current?.drawdown_pct == null ? '—' : `${format(current.drawdown_pct)}%`}</dd></div>
      </dl>
      {error && <p role="alert" className="error">{translateError(error)}</p>}
      {result?.currency === currency && (result.points.length > 0
        ? <ResearchCurve curve={result.points} metric={metric} />
        : <p className="hint">{t('Equity history appears after the first verified valuations.')}</p>)}
    </div>
  </section>
}
