import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'
import type { ModelArtifact } from './ResearchModels'

type ActiveModel = { symbol: string; timeframe: string; version: string }
type Metrics = { net_return_pct: number; max_drawdown_pct: number; expectancy: number | null; trade_count: number;
  promotion_expectancy_interval?: [number, number] | null }
type Comparison = {
  id: number; start: number; end: number; bars: number; eligible: boolean; champion: string | null; challenger: string;
  champion_metrics: Metrics; challenger_metrics: Metrics; checks: Record<string, boolean>
  stress?: { fee_bps: number; slippage_bps: number; net_return_pct: number }
}

const criteria: Record<string, string> = {
  enough_trades: 'At least 30 completed trades',
  positive_expectancy: 'Positive expectancy after costs',
  positive_confidence_interval: 'Lower bound of the 95% expectancy interval is above zero',
  passes_cost_stress: 'Positive return and expectancy with higher costs',
  better_net_return: 'Better net return than champion',
  acceptable_drawdown: 'Drawdown within the promotion limit',
}

export function ModelControls({ model }: { model: ModelArtifact }) {
  const { t, format, timestamp, error: translateError } = useLocale()
  const [active, setActive] = useState<ActiveModel[]>([])
  const [comparison, setComparison] = useState<Comparison | null>(null)
  const [confirmed, setConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const { symbol, timeframe } = model.config
  const current = active.find(slot => slot.symbol === symbol && slot.timeframe === timeframe)?.version

  async function refresh(signal?: AbortSignal) {
    const data = await api<{ active: ActiveModel[] }>('/model-governance', { signal })
    if (!signal?.aborted) setActive(data.active)
  }

  useEffect(() => {
    const control = new AbortController()
    void refresh(control.signal).catch(failure => { if (!control.signal.aborted) setError(failure.message) })
    return () => control.abort()
  }, [])

  async function operate(operation: 'evaluate' | 'promote' | 'rollback') {
    setBusy(true)
    setError('')
    setNotice('')
    try {
      if (operation === 'evaluate') {
        const report = await api<Comparison>('/model-governance/shadow', {
          method: 'POST', body: JSON.stringify({ version: model.version }),
        })
        setComparison(report)
      } else {
        const path = operation === 'promote' ? `/model-governance/shadow/${comparison?.id}/promote` : '/model-governance/rollback'
        const data = { symbol, timeframe, version: operation === 'promote' ? model.version : current, confirm: true }
        await api(path, { method: 'POST', body: JSON.stringify(data) })
        setComparison(null)
        await refresh()
        setNotice(operation === 'promote' ? 'Model activation recorded.' : 'Model rollback recorded.')
      }
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Local request failed.')
    } finally {
      setBusy(false)
      setConfirmed(false)
    }
  }

  return <div className="border-top pt-4 grid grid-cols-1 gap-3">
    <h3>{t('Shadow portfolio')}</h3>
    <p className="hint">{t('Active model')} · {current ?? t('Technical baseline')}</p>
    <p className="hint">{t('Shadow evaluation uses at least 60 new candles and keeps balances separate from the paper account.')}</p>
    <button className="button outline justify-self-start" disabled={busy || current === model.version}
      onClick={() => void operate('evaluate')}>{t('Compare in shadow')}</button>
    {comparison && <>
      <p className="hint">{timestamp(comparison.start)} – {timestamp(comparison.end)} · {t('{count} candles', { count: format(comparison.bars, 0) })}</p>
      <div className="table-scroll">
        <table><thead><tr>{['Model version', 'Net return', 'Drawdown', 'Expectancy', 'Trades'].map(label =>
          <th scope="col" key={label}>{t(label)}</th>)}</tr></thead>
          <tbody>{[[comparison.champion ?? t('Technical baseline'), comparison.champion_metrics],
            [comparison.challenger, comparison.challenger_metrics]].map(([name, raw]) => {
              const metrics = raw as Metrics
              return <tr key={name as string}><td>{name as string}</td><td>{format(metrics.net_return_pct)}%</td>
                <td>{format(metrics.max_drawdown_pct)}%</td><td>{format(metrics.expectancy)}</td><td>{format(metrics.trade_count, 0)}</td></tr>
            })}</tbody>
        </table>
      </div>
      {comparison.challenger_metrics.promotion_expectancy_interval && <p className="hint">
        {t('Expectancy interval (95%)')} {comparison.challenger_metrics.promotion_expectancy_interval.map(value => format(value)).join(' – ')}
      </p>}
      {comparison.stress && <p className="hint">{t('Cost stress uses {fee} bps fee and {slippage} bps slippage. Net return {value}%.', {
        fee: format(comparison.stress.fee_bps, 2), slippage: format(comparison.stress.slippage_bps, 2),
        value: format(comparison.stress.net_return_pct),
      })}</p>}
      <ul className="hint">{Object.entries(comparison.checks).map(([key, passed]) =>
        <li key={key}>{t(criteria[key])} · {t(passed ? 'Passed' : 'Failed')}</li>)}</ul>
    </>}
    {!!(current || comparison?.eligible) && <div className="grid gap-2">
      <label className="check-field"><input type="checkbox" checked={confirmed} disabled={busy}
        onChange={event => setConfirmed(event.target.checked)} />{t('Confirm this model change')}</label>
      <div className="flex flex-wrap gap-2">
        {comparison?.eligible && <button className="button primary" disabled={busy || !confirmed}
          onClick={() => void operate('promote')}>{t('Activate challenger')}</button>}
        {current && <button className="button outline" disabled={busy || !confirmed}
          onClick={() => void operate('rollback')}>{t('Roll back active model')}</button>}
      </div>
    </div>}
    {error && <p className="error" role="alert">{translateError(error)}</p>}
    {notice && <p className="hint" role="status">{t(notice)}</p>}
  </div>
}
