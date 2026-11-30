import { useState, type FormEvent } from 'react'
import { FlaskConical } from 'lucide-react'
import { api, format, strategies, timestamp, type Asset, type Research as Result } from './api'

export function ResearchPage({ assets, initial }: { assets: Asset[]; initial: string }) {
  const [symbol, setSymbol] = useState(assets.find(asset => asset.symbol === initial && asset.provider)?.symbol ?? assets[0].symbol)
  const [holdout, setHoldout] = useState(30)
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<Result | null>(null)
  const [period, setPeriod] = useState<'out_of_sample' | 'earlier'>('out_of_sample')
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)

  async function run(event: FormEvent) {
    event.preventDefault()
    setError('')
    setResult(null)
    setRunning(true)
    try {
      if (file && file.size > 2_000_000) throw new Error('Choose a CSV under 2 MB.')
      const csv = file ? await file.text() : null
      const report = await api<Result>('/backtest', {
        method: 'POST', body: JSON.stringify({ symbol, test_pct: holdout, csv }),
      })
      setResult(report)
      setPeriod('out_of_sample')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Backtest unavailable.')
    } finally {
      setRunning(false)
    }
  }

  return <div className="grid gap-5">
    <form className="panel panel-pad" onSubmit={run}>
      <div className="flex items-center gap-2"><FlaskConical size={19} /><h2>Strategy comparison</h2></div>
      <p className="hint mt-2">Four rule-based strategies run on closed one-minute candles with your current execution costs and risk settings.</p>
      <fieldset className="form-grid mt-4" disabled={running}>
        <label className="field">Asset
          <select value={symbol} onChange={event => setSymbol(event.target.value)}>
            {assets.filter(asset => asset.provider).map(asset => <option key={asset.symbol}>{asset.symbol}</option>)}
          </select>
        </label>
        <label className="field">Out-of-sample share
          <select value={holdout} onChange={event => setHoldout(Number(event.target.value))}>
            {[20, 25, 30, 35, 40, 45].map(value => <option key={value} value={value}>{value}%</option>)}
          </select>
        </label>
        <label className="field">Historical CSV (optional)
          <input type="file" accept=".csv,text/csv" onChange={event => setFile(event.target.files?.[0] ?? null)} />
        </label>
      </fieldset>
      <p className="hint mt-3">Leave the file blank to use stored provider candles. CSV columns are time, open, high, low, close, volume.</p>
      <button className="button primary mt-4" disabled={running}>{running ? 'Running backtest…' : 'Run comparison'}</button>
      {error && <p role="alert" className="error mt-4">{error}</p>}
    </form>
    {result && <section className="panel">
      <div className="panel-heading flex-wrap justify-between">
        <h2>Strategy rankings</h2>
        <div className="segmented">
          <button className={period === 'out_of_sample' ? 'selected' : ''} onClick={() => setPeriod('out_of_sample')}>Out of sample</button>
          <button className={period === 'earlier' ? 'selected' : ''} onClick={() => setPeriod('earlier')}>Earlier period</button>
        </div>
      </div>
      <p className="hint px-5 py-3">{result.total_bars} candles · Holdout {result.test_bars} candles · {timestamp(result.test_start)} – {timestamp(result.end)}</p>
      <div className="table-scroll">
        <table><thead><tr><th>Strategy</th><th>Net return</th><th>Drawdown</th><th>Sharpe / bar</th><th>Costs ({result.currency})</th><th>Fills</th><th>Holdout score</th></tr></thead>
          <tbody>{result.results.map(row => {
            const metrics = row[period]
            return <tr key={row.strategy}><td><strong>{strategies[row.strategy]}</strong></td>
              <td className={metrics.net_return_pct < 0 ? 'negative' : 'positive'}>{format(metrics.net_return_pct)}%</td>
              <td>{format(metrics.max_drawdown_pct)}%</td><td>{format(metrics.sharpe_per_bar, 3)}</td>
              <td>{format(metrics.costs)}</td><td>{metrics.fills}</td><td>{format(row.score, 3)}</td></tr>
          })}</tbody>
        </table>
      </div>
      <p className="hint panel-pad">Holdout score = 100 × per-bar Sharpe + net return (%) − max drawdown (%). Results are historical estimates.</p>
    </section>}
  </div>
}
