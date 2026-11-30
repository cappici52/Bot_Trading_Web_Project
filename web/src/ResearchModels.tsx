import { useEffect, useState, type FormEvent } from 'react'
import { api, type Asset } from './api'
import { useLocale } from './locale'
import { ModelControls } from './ModelControls'

interface Evaluation {
  start: number
  end: number
  classification: {
    count: number
    brier?: number
    roc_auc?: number | null
    precision?: number
    recall?: number
  }
  strategies: Record<string, { net_return_pct: number; max_drawdown_pct: number; costs: number; trade_count: number }>
}

export interface ModelArtifact {
  version: string
  config: { timeframe: string; symbol: string; model: string; purge: number; label_horizon: number }
  report: { folds: Evaluation[]; final: Evaluation }
}

const labels: Record<string, string> = {
  buy_and_hold: 'Buy and hold', ema: 'Simple EMA', technical: 'Technical baseline', ml_only: 'ML only', hybrid: 'Hybrid strategy',
}

export function ResearchModels({ assets }: { assets: Asset[] }) {
  const { t, format, timestamp, error: translateError } = useLocale()
  const cryptoAssets = assets.filter(asset => asset.currency === 'USDT')
  const [symbol, setSymbol] = useState(cryptoAssets[0]?.symbol ?? '')
  const [timeframe, setTimeframe] = useState('1h')
  const [models, setModels] = useState<ModelArtifact[]>([])
  const [version, setVersion] = useState('')
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const current = models.find(model => model.version === version)

  useEffect(() => {
    const controller = new AbortController()
    void api<{ artifact: ModelArtifact }[]>('/models', { signal: controller.signal })
      .then(rows => { if (!controller.signal.aborted) setModels(rows.map(row => row.artifact)) })
      .catch(cause => { if (!controller.signal.aborted) setError(cause.message) })
    return () => controller.abort()
  }, [])

  async function train(event: FormEvent) {
    event.preventDefault()
    setError('')
    setRunning(true)
    try {
      const model = await api<ModelArtifact>('/models/train', { method: 'POST', body: JSON.stringify({ symbol, timeframe }) })
      setModels(rows => [model, ...rows.filter(item => item.version !== model.version)])
      setVersion(model.version)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Local training unavailable.')
    } finally {
      setRunning(false)
    }
  }

  return <section className="panel">
    <div className="panel-heading"><h2>{t('Local model research')}</h2></div>
    <div className="panel-pad grid grid-cols-1 gap-3">
      <p className="hint">{t('Train on closed crypto candles with CPU. Scores reflect the historical label, not a guarantee of profit.')}</p>
      <form onSubmit={train} noValidate>
        <fieldset className="form-grid" disabled={running}>
          <label className="field">{t('Training asset')}
            <select value={symbol} onChange={event => setSymbol(event.target.value)}>
              {cryptoAssets.map(asset => <option key={asset.symbol}>{asset.symbol}</option>)}
            </select>
          </label>
          <label className="field">{t('Timeframe')}
            <select value={timeframe} onChange={event => setTimeframe(event.target.value)}>
              {['1h', '4h', '1d'].map(value => <option key={value}>{value}</option>)}
            </select>
          </label>
        </fieldset>
        <button className="button primary mt-3" disabled={running || !symbol}>{t(running ? 'Training on CPU…' : 'Train local model')}</button>
      </form>
      {error && <p className="error" role="alert">{translateError(error)}</p>}
      {models.length > 0 && <label className="field">{t('Model version')}
        <select value={version} onChange={event => setVersion(event.target.value)}>
          <option value="">{t('Choose a model version')}</option>
          {models.map(model => <option key={model.version} value={model.version}>{model.config.symbol} · {model.config.timeframe} · {model.version}</option>)}
        </select>
      </label>}
      {current && <>
        <p className="hint">{t('Final holdout')} · {timestamp(current.report.final.start)} – {timestamp(current.report.final.end)}</p>
        <div className="table-scroll">
          <table><thead><tr>{['Strategy', 'Net return', 'Drawdown', 'Costs', 'Trades'].map(label => <th key={label} scope="col">{t(label)}</th>)}</tr></thead>
            <tbody>{Object.entries(current.report.final.strategies).map(([key, row]) => <tr key={key}>
              <td>{t(labels[key])}</td><td>{format(row.net_return_pct)}%</td><td>{format(row.max_drawdown_pct)}%</td>
              <td>{format(row.costs)}</td><td>{format(row.trade_count, 0)}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <h3>{t('Model evaluation')}</h3>
        <div className="table-scroll">
          <table><thead><tr>{['Period', 'Samples', 'Precision', 'Recall', 'ROC-AUC', 'Brier score'].map(label => <th key={label} scope="col">{t(label)}</th>)}</tr></thead>
            <tbody>{[...current.report.folds, current.report.final].map((fold, index) => <tr key={fold.start}>
              <td>{index === current.report.folds.length ? t('Final holdout') : t('Validation fold {index}', { index: index + 1 })}</td>
              <td>{format(fold.classification.count, 0)}</td><td>{format(fold.classification.precision, 3)}</td>
              <td>{format(fold.classification.recall, 3)}</td><td>{format(fold.classification.roc_auc, 3)}</td>
              <td>{format(fold.classification.brier, 3)}</td>
            </tr>)}</tbody>
          </table>
        </div>
        <ModelControls key={current.version} model={current} />
      </>}
    </div>
  </section>
}
