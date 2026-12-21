import { useState, type FormEvent } from 'react'
import { FlaskConical } from 'lucide-react'
import { api, type Asset, type WalkForwardReport } from './api'
import { useLocale } from './locale'
import { ResearchCurve } from './ResearchCurve'
import { ResearchModels } from './ResearchModels'
import { PooledValidation } from './PooledValidation'

const labels: Record<string, string> = {
  buy_and_hold: 'Buy and hold', ema: 'Simple EMA', technical: 'Technical baseline',
}

export function ResearchPage({ assets, initial }: { assets: Asset[]; initial: string }) {
  const { t, format, timestamp, error: translateError } = useLocale()
  const [symbol, setSymbol] = useState(assets.find(asset => asset.symbol === initial && asset.provider)?.symbol ?? assets[0].symbol)
  const [holdout, setHoldout] = useState(25)
  const [timeframe, setTimeframe] = useState('1h')
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<WalkForwardReport | null>(null)
  const [selected, setSelected] = useState('technical')
  const [chart, setChart] = useState<'equity' | 'drawdown_pct'>('equity')
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)
  const selection = result?.results.find(row => row.strategy === selected)
  const reversedDates = !!(start && end && start > end)

  async function run(event: FormEvent) {
    event.preventDefault()
    if (reversedDates) {
      setError('Start date must precede end date.')
      document.getElementById('research-end')?.focus()
      return
    }
    setError('')
    setRunning(true)
    try {
      if (file && file.size > 2_000_000) throw new Error('Choose a CSV under 2 MB.')
      const csv = file ? await file.text() : null
      const report = await api<WalkForwardReport>('/backtests', { method: 'POST', body: JSON.stringify({
        symbol, timeframe, test_pct: holdout, csv,
        start_time: start ? Date.parse(start) : null, end_time: end ? Date.parse(end) + 86_400_000 : null,
      }) })
      setResult(report)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Backtest unavailable.')
    } finally {
      setRunning(false)
    }
  }

  return <div className="grid gap-5">
    <PooledValidation />
    <form className="panel panel-pad" noValidate onSubmit={run}>
      <div className="flex items-center gap-2"><FlaskConical size={19} /><h2>{t('Walk-forward research')}</h2></div>
      <p className="hint mt-2">{t('Compare three baselines on three chronological folds and a separate final holdout.')}</p>
      <fieldset className="form-grid mt-4" disabled={running}>
        <label className="field">{t('Asset')}
          <select value={symbol} onChange={event => setSymbol(event.target.value)}>
            {assets.filter(asset => asset.provider).map(asset => <option key={asset.symbol}>{asset.symbol}</option>)}
          </select>
        </label>
        <label className="field">{t('Timeframe')}
          <select value={timeframe} onChange={event => setTimeframe(event.target.value)}>
            {['1h', '4h', '1d'].map(interval => <option key={interval}>{interval}</option>)}
          </select>
        </label>
        <label className="field">{t('Out-of-sample share')}
          <select value={holdout} onChange={event => setHoldout(Number(event.target.value))}>
            {[20, 25, 30, 35, 40, 45].map(value => <option key={value} value={value}>{value}%</option>)}
          </select>
        </label>
        <label className="field">{t('Start date (UTC)')}<input type="date" value={start} onChange={event => setStart(event.target.value)} /></label>
        <label className="field">{t('End date (UTC)')}<input id="research-end" type="date" value={end}
          aria-invalid={reversedDates || undefined} aria-describedby={error ? 'research-error' : undefined}
          onChange={event => setEnd(event.target.value)} /></label>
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
      {error && <p id="research-error" role="alert" className="error mt-4">{translateError(error)}</p>}
    </form>
    {result && selection && <section className="panel">
      <div className="panel-heading"><h2>{t('Final holdout')}</h2></div>
      <p className="hint panel-pad">{result.symbol} · {result.timeframe} · {result.currency} · {timestamp(result.holdout_start)} – {timestamp(result.end)}</p>
      <div className="table-scroll">
        <table><thead><tr>{['Strategy', 'Net return', 'Drawdown', 'Sharpe', 'Expectancy', 'Profit factor', 'Costs', 'Trades']
          .map(label => <th key={label} scope="col">{t(label)}</th>)}</tr></thead>
          <tbody>{result.results.map(({ strategy, final }) => <tr key={strategy}>
            <td>{t(labels[strategy] ?? strategy)}</td><td>{format(final.net_return_pct)}%</td><td>{format(final.max_drawdown_pct)}%</td>
            <td>{format(final.sharpe, 3)}</td><td>{format(final.expectancy)}</td><td>{format(final.profit_factor)}</td>
            <td>{format(final.costs)}</td><td>{format(final.trade_count, 0)}</td>
          </tr>)}</tbody>
        </table>
      </div>
      <div className="panel-pad grid grid-cols-1 gap-3">
        <div className="form-grid">
          <label className="field">{t('Strategy')}
            <select value={selected} onChange={event => setSelected(event.target.value)}>
              {result.results.map(({ strategy }) => <option key={strategy} value={strategy}>{t(labels[strategy] ?? strategy)}</option>)}
            </select>
          </label>
          <label className="field">{t('Chart')}
            <select value={chart} onChange={event => setChart(event.target.value as typeof chart)}>
              <option value="equity">{t('Equity curve')}</option><option value="drawdown_pct">{t('Drawdown curve')}</option>
            </select>
          </label>
        </div>
        <ResearchCurve curve={selection.final.curve} metric={chart} />
        <p className="hint">{t('Historical estimates include modeled costs. Each period starts with a fresh portfolio.')}</p>
        {!!result.interval_gaps && <p className="hint">{t('Intervals without bars: {count}. The dataset may omit closed sessions or have gaps.',
          { count: format(result.interval_gaps, 0) })}</p>}
        <dl className="chart-caption feed-details">
          <div><dt>{t('Win rate')}</dt><dd>{selection.final.win_rate == null ? '—' : `${format(selection.final.win_rate * 100)}%`}</dd></div>
          <div><dt>{t('Average win')}</dt><dd>{format(selection.final.average_win)}</dd></div>
          <div><dt>{t('Average loss')}</dt><dd>{format(selection.final.average_loss)}</dd></div>
          <div><dt>{t('Time in market')}</dt><dd>{format(selection.final.time_in_market_pct)}%</dd></div>
          <div><dt>{t('Turnover')}</dt><dd>{format(selection.final.turnover)}</dd></div>
        </dl>
        {selection.final.small_sample && <p className="hint">{t('Fewer than 30 completed trades. Interpret the estimates with care.')}</p>}
        {selection.final.expectancy_interval && <p className="hint">{t('Expectancy interval (95%)')} {selection.final.expectancy_interval.map(value => format(value)).join(' – ')}</p>}
        <h3>{t('Validation folds')}</h3>
        <div className="table-scroll">
          <table><thead><tr>{['Period', 'Net return', 'Drawdown', 'Costs', 'Trades'].map(label => <th scope="col" key={label}>{t(label)}</th>)}</tr></thead>
            <tbody>{selection.folds.map(({ start, end, metrics }) => <tr key={start}>
              <td>{timestamp(start)} – {timestamp(end)}</td><td>{format(metrics.net_return_pct)}%</td>
              <td>{format(metrics.max_drawdown_pct)}%</td><td>{format(metrics.costs)}</td><td>{format(metrics.trade_count, 0)}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <details>
          <summary className="cursor-pointer">{t('Backtest fills')} ({format(selection.final.fills.length, 0)})</summary>
          {selection.final.fills.length > 0 ? <div className="table-scroll mt-2">
            <table><thead><tr>{['Time', 'Side', 'Quantity', 'Fill price', 'Fees', 'Spread + slip', 'Reason']
              .map(label => <th scope="col" key={label}>{t(label)}</th>)}</tr></thead>
              <tbody>{selection.final.fills.map((fill, index) => <tr key={`${fill.time}-${index}`}>
                <td>{timestamp(fill.time)}</td><td>{t(fill.side)}</td><td>{format(fill.quantity, 8)}</td>
                <td>{format(fill.price)}</td><td>{format(fill.fee)}</td><td>{format(fill.friction)}</td><td>{t(fill.reason)}</td>
              </tr>)}</tbody>
            </table>
          </div> : <p className="hint mt-2">{t('No fills yet. Filled orders will appear here.')}</p>}
        </details>
      </div>
    </section>}
    <ResearchModels assets={assets} />
  </div>
}
