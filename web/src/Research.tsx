import { useState, type FormEvent } from 'react'
import { FlaskConical } from 'lucide-react'
import { api, strategies, type Asset, type Research as Result } from './api'
import { useLocale } from './locale'

export function ResearchPage({ assets, initial }: { assets: Asset[]; initial: string }) {
  const { t, format, timestamp, error: translateError } = useLocale()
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
    <form className="panel panel-pad" noValidate onSubmit={run}>
      <div className="flex items-center gap-2"><FlaskConical size={19} /><h2>{t('Strategy comparison')}</h2></div>
      <p className="hint mt-2">{t('Four rule-based strategies run on closed one-minute candles with your current execution costs and risk settings.')}</p>
      <fieldset className="form-grid mt-4" disabled={running}>
        <label className="field">{t('Asset')}
          <select value={symbol} onChange={event => setSymbol(event.target.value)}>
            {assets.filter(asset => asset.provider).map(asset => <option key={asset.symbol}>{asset.symbol}</option>)}
          </select>
        </label>
        <label className="field">{t('Out-of-sample share')}
          <select value={holdout} onChange={event => setHoldout(Number(event.target.value))}>
            {[20, 25, 30, 35, 40, 45].map(value => <option key={value} value={value}>{value}%</option>)}
          </select>
        </label>
        <div className="field">
          <label htmlFor="historical-csv">{t('Historical CSV (optional)')}</label>
          <div className="csv-picker">
            <input id="historical-csv" className="sr-only" type="file" accept=".csv,text/csv" aria-describedby="csv-name csv-help"
              onChange={event => setFile(event.target.files?.[0] ?? null)} />
            <label htmlFor="historical-csv" className="button outline csv-button">{t('Choose CSV')}</label>
            <span id="csv-name" className="csv-name" title={file?.name}>{file?.name ?? t('No file selected')}</span>
          </div>
        </div>
      </fieldset>
      <p id="csv-help" className="hint mt-3">{t('Leave the file blank to use stored provider candles. CSV columns are time, open, high, low, close, volume.')}</p>
      <button className="button primary mt-4" disabled={running}>{t(running ? 'Running backtest…' : 'Run comparison')}</button>
      {error && <p role="alert" className="error mt-4">{translateError(error)}</p>}
    </form>
    {result && <section className="panel">
      <div className="panel-heading flex-wrap justify-between">
        <h2>{t('Strategy rankings')}</h2>
        <div className="segmented">
          <button aria-pressed={period === 'out_of_sample'} className={period === 'out_of_sample' ? 'selected' : ''} onClick={() => setPeriod('out_of_sample')}>{t('Out of sample')}</button>
          <button aria-pressed={period === 'earlier'} className={period === 'earlier' ? 'selected' : ''} onClick={() => setPeriod('earlier')}>{t('Earlier period')}</button>
        </div>
      </div>
      <p className="hint px-5 py-3">{t('{total} candles · Holdout {test} candles · {start} – {end}', {
        total: format(result.total_bars, 0), test: format(result.test_bars, 0),
        start: timestamp(result.test_start), end: timestamp(result.end),
      })}</p>
      <div className="table-scroll">
        <table><thead><tr><th>{t('Strategy')}</th><th>{t('Net return')}</th><th>{t('Drawdown')}</th><th>{t('Sharpe / bar')}</th><th>{t('Costs')} ({result.currency})</th><th>{t('Fills')}</th><th>{t('Holdout score')}</th></tr></thead>
          <tbody>{result.results.map(row => {
            const metrics = row[period]
            return <tr key={row.strategy}><td><strong>{t(strategies[row.strategy])}</strong></td>
              <td className={metrics.net_return_pct < 0 ? 'negative' : 'positive'}>{format(metrics.net_return_pct)}%</td>
              <td>{format(metrics.max_drawdown_pct)}%</td><td>{format(metrics.sharpe_per_bar, 3)}</td>
              <td>{format(metrics.costs)}</td><td>{format(metrics.fills, 0)}</td><td>{format(row.score, 3)}</td></tr>
          })}</tbody>
        </table>
      </div>
      <p className="hint panel-pad">{t('Holdout score = 100 × per-bar Sharpe + net return (%) − max drawdown (%). Results are historical estimates.')}</p>
    </section>}
  </div>
}
