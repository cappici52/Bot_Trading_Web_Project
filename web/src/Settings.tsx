import { useState } from 'react'
import type { FormEvent } from 'react'
import { type Settings, strategies } from './api'
import { useLocale } from './locale'

type NumericKey = Exclude<keyof Settings, 'strategy' | 'auto_trade' | 'signal_mode'>
const fields: Record<string, [NumericKey, string, number, number][]> = {
  'Virtual capital': [['usdt_capital', 'USDT capital', 100, 1e9], ['usd_capital', 'USD capital', 100, 1e9]],
  'Position and account risk': [
    ['allocation_pct', 'Order allocation (%)', 0.01, 100], ['max_exposure_pct', 'Max account exposure (%)', 0.01, 100],
    ['risk_per_trade_pct', 'Risk per trade (%)', 0.01, 100], ['daily_loss_pct', 'Daily loss limit (%)', 0.01, 100],
    ['max_positions', 'Maximum open positions', 1, 100],
    ['max_drawdown_pct', 'Account drawdown limit (%)', 0.01, 100], ['stop_loss_pct', 'Stop loss (%)', 0.01, 100],
    ['take_profit_pct', 'Take profit (%)', 0.01, 1000], ['trailing_stop_pct', 'Trailing stop (%)', 0, 100],
  ],
  'Execution costs': [
    ['fee_bps', 'Fee (bps)', 0, 500], ['spread_bps', 'Spread (bps)', 0, 500],
    ['slippage_bps', 'Slippage (bps)', 0, 500], ['latency_ms', 'Latency (ms)', 0, 30_000],
  ],
  'Dashboard updates': [['refresh_interval_ms', 'Update interval (ms)', 250, 5000]],
}
const wholeNumbers: NumericKey[] = ['latency_ms', 'max_positions', 'refresh_interval_ms']

export function SettingsPage({ settings, save, busy }: { settings: Settings; save: (next: Settings) => Promise<boolean>; busy: boolean }) {
  const { t, format } = useLocale()
  const [draft, setDraft] = useState(settings)
  const [validated, setValidated] = useState(false)
  const dirty = JSON.stringify(draft) !== JSON.stringify(settings)
  const invalid = Object.values(fields).flat().find(([key, , min, max]) =>
    !Number.isFinite(draft[key]) || draft[key] < min || draft[key] > max ||
    (wholeNumbers.includes(key) && !Number.isInteger(draft[key])))
  async function submit(event: FormEvent) {
    event.preventDefault()
    setValidated(true)
    if (invalid) {
      document.getElementById(invalid[0])?.focus()
      return
    }
    await save(draft)
  }
  return <form noValidate onSubmit={submit} className="settings-layout">
    <section className="panel panel-pad">
      <h2>{t('Automation')}</h2>
      <div className="form-grid mt-4">
        <label className="field">{t('Strategy')}
          <select value={draft.strategy} onChange={event => setDraft({ ...draft, strategy: event.target.value })}>
            {Object.entries(strategies).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}
          </select>
        </label>
        <label className="field">{t('Signal mode')}
          <select value={draft.signal_mode} onChange={event => setDraft({ ...draft, signal_mode: event.target.value as Settings['signal_mode'] })}>
            <option value="technical">{t('Technical baseline')}</option>
            <option value="hybrid">{t('Hybrid strategy')}</option>
          </select>
        </label>
        <label className="check-field"><input type="checkbox" checked={draft.auto_trade}
          onChange={event => setDraft({ ...draft, auto_trade: event.target.checked })} />
          {t('Enable automatic paper orders')}</label>
      </div>
    </section>
    {Object.entries(fields).map(([group, inputs]) => <section className="panel panel-pad" key={group}>
      <h2>{t(group)}</h2>
      <div className="form-grid mt-4">
        {inputs.map(([key, label, min, max]) => <label className="field" key={key}>{t(label)}
          <input id={key} required type="number" min={min} max={max} step={wholeNumbers.includes(key) ? 1 : 'any'}
            aria-invalid={validated && invalid?.[0] === key || undefined}
            aria-describedby={validated && invalid?.[0] === key ? `${key}-error` : undefined}
            value={Number.isNaN(draft[key]) ? '' : draft[key]}
            onChange={event => setDraft({ ...draft, [key]: event.currentTarget.valueAsNumber })} />
          {validated && invalid?.[0] === key && <span id={`${key}-error`} className="negative" role="alert">{t(
            wholeNumbers.includes(key) ? 'Enter a whole number from {min} to {max}.' : 'Enter a value from {min} to {max}.',
            { min: format(min, Number.isInteger(min) ? 0 : 2), max: format(max, 0) },
          )}</span>}
        </label>)}
      </div>
      {group === 'Position and account risk' && <p className="hint mt-3">{t('Set trailing stop to zero to disable it.')}</p>}
    </section>)}
    <div className="flex flex-wrap items-center gap-3">
      <button className="button primary" disabled={!dirty || busy}>{t('Save settings')}</button>
      <button className="button outline" type="button" disabled={!dirty || busy} onClick={() => { setDraft(settings); setValidated(false) }}>{t('Discard changes')}</button>
    </div>
  </form>
}
