import { useEffect, useState } from 'react'
import { api, type Asset } from './api'
import { useLocale } from './locale'

type Note = {id: number; time: number; symbol: string; note: string}
export function Journal({assets, initial}: {assets: Asset[]; initial: string}) {
  const {t, timestamp} = useLocale()
  const [symbol, select] = useState(initial)
  const [note, edit] = useState('')
  const [notes, setNotes] = useState<Note[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const [version, refresh] = useState(0)
  const [copied, setCopied] = useState('')
  async function copyNotes() {
    const rows = notes.map(n => [new Date(n.time).toISOString(),n.symbol,
      n.note.replace(/[\t\r\n]+/g,' ').replace(/^(\s*[=+@-])/, "'$1")].join('\t'))
    try {
      await navigator.clipboard.writeText(['UTC\tSymbol\tNote', ...rows].join('\n'))
      setCopied('Copied')
    } catch { setCopied('Copy failed') }
  }
  useEffect(() => {
    const controller = new AbortController()
    api<Note[]>('/journal', {signal: controller.signal}).then(rows => {
      if (!controller.signal.aborted) { setNotes(rows); setError(false) }
    }).catch(() => { if (!controller.signal.aborted) setError(true) })
    return () => controller.abort()
  }, [version])
  return <div className="desk-lower">
    <form className="panel panel-pad grid gap-3 content-start" onSubmit={async e => {
      e.preventDefault()
      setBusy(true)
      try {
        await api('/journal', {method: 'POST', body: JSON.stringify({symbol, note})})
        edit('')
        refresh(n => n + 1)
      } catch { setError(true) } finally { setBusy(false) }
    }}>
      <label className="field">{t('Find a symbol')}<select value={symbol} disabled={busy} onChange={e => select(e.target.value)}>
        {assets.map(a => <option key={a.symbol}>{a.symbol}</option>)}</select></label>
      <label className="field">{t('Market notes')}<textarea value={note} rows={6} disabled={busy}
        onChange={e => edit(e.target.value)} required maxLength={2000}/></label>
      <button className="button primary" disabled={busy || !note.trim()}>{t('Save note')}</button>
      {error && <p className="error" role="alert">{t('Journal unavailable')}</p>}
    </form>
    <section className="panel"><div className="desk-row"><h2>{t('Recent notes')} ({notes.length})</h2>
      <button disabled={!notes.length} onClick={copyNotes}>{t('Copy TSV')}</button><span role="status">{t(copied)}</span></div>
      {notes.map(row => <article key={row.id} className="panel-pad"><strong>{row.symbol}</strong> · {timestamp(row.time)}
        <p className="whitespace-pre-wrap wrap-anywhere">{row.note}</p></article>)}
      {!error && !notes.length && <p className="empty">{t('No saved notes')}</p>}
    </section>
  </div>
}
