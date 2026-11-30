import { useState } from 'react'
import type { FormEvent } from 'react'
import { type Settings, strategies } from './api'

type NumericKey = Exclude<keyof Settings, 'strategy' | 'auto_trade'>
const fields: Record<string, [NumericKey, string, number, number][]> = {
  'Virtual capital': [['usdt_capital', 'USDT capital', 100, 1e9], ['usd_capital', 'USD capital', 100, 1e9]],
  'Position and account risk': [
    ['allocation_pct', 'Order allocation (%)', 0.01, 100], ['max_exposure_pct', 'Max account exposure (%)', 0.01, 100],
    ['max_drawdown_pct', 'Account drawdown limit (%)', 0.01, 100], ['stop_loss_pct', 'Stop loss (%)', 0.01, 100],
    ['take_profit_pct', 'Take profit (%)', 0.01, 1000], ['trailing_stop_pct', 'Trailing stop (%)', 0, 100],
  ],
  'Execution costs': [
    ['fee_bps', 'Fee (bps)', 0, 500], ['spread_bps', 'Spread (bps)', 0, 500],
    ['slippage_bps', 'Slippage (bps)', 0, 500], ['latency_ms', 'Latency (ms)', 0, 30_000],
  ],
}

export function SettingsPage({ settings, save, busy }: { settings: Settings; save: (next: Settings) => Promise<boolean>; busy: boolean }) {
  const [draft, setDraft] = useState(settings)
  const dirty = JSON.stringify(draft) !== JSON.stringify(settings)
  async function submit(event: FormEvent) {
    event.preventDefault()
    await save(draft)
  }
  return <form onSubmit={submit} className="settings-layout">
    <section className="panel panel-pad">
      <h2>Automation</h2>
      <div className="form-grid mt-4">
        <label className="field">Strategy
          <select value={draft.strategy} onChange={event => setDraft({ ...draft, strategy: event.target.value })}>
            {Object.entries(strategies).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </label>
        <label className="check-field"><input type="checkbox" checked={draft.auto_trade}
          onChange={event => setDraft({ ...draft, auto_trade: event.target.checked })} />
          Enable automatic paper orders</label>
      </div>
    </section>
    {Object.entries(fields).map(([group, inputs]) => <section className="panel panel-pad" key={group}>
      <h2>{group}</h2>
      <div className="form-grid mt-4">
        {inputs.map(([key, label, min, max]) => <label className="field" key={key}>{label}
          <input required type="number" min={min} max={max} step={key === 'latency_ms' ? 1 : 'any'}
            value={Number.isNaN(draft[key]) ? '' : draft[key]}
            onChange={event => setDraft({ ...draft, [key]: event.currentTarget.valueAsNumber })} />
        </label>)}
      </div>
      {group === 'Position and account risk' && <p className="hint mt-3">Set trailing stop to zero to disable it.</p>}
    </section>)}
    <div className="flex flex-wrap items-center gap-3">
      <button className="button primary" disabled={!dirty || busy}>Save settings</button>
      <button className="button outline" type="button" disabled={!dirty || busy} onClick={() => setDraft(settings)}>Discard changes</button>
    </div>
  </form>
}
