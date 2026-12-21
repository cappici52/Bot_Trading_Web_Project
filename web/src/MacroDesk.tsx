import type { Asset, Bar } from './api'
import { useEffect, useState } from 'react'
import { api } from './api'
import { useLocale } from './locale'
import { FedNews } from './SetupWatch'
import { Journal } from './Journal'
import { analyse, closedBars, correlation } from './technical'

type Report<T> = {checked: number; data: T}
type Row = {month: string; value: number}
type Meetings = [string,string][]
type Data = Record<string, Row[]>

function useReport<T>(source: string) {
  const [report, set] = useState<Report<T> | null>()
  useEffect(() => {
    const controller = new AbortController()
    const load = () => api<Report<T> | null>('/macro/' + source, {signal:controller.signal})
      .then(set).catch(() => set(null))
    void load()
    const timer = window.setInterval(load, 3600000)
    return () => { controller.abort(); clearInterval(timer) }
  }, [source])
  return report
}

export function MacroDesk({assets, symbol}: {assets: Asset[]; symbol: string}) {
  const {t, format, timestamp} = useLocale()
  const meetings = useReport<Meetings>('fed')
  const bls = useReport<Data>('bls')
  const [past, toggle] = useState(false)
  const [calendar, choose] = useState(true)
  const [history, update] = useState<Record<string,Bar[]>>({})
  const today = new Intl.DateTimeFormat('sv-SE',{timeZone:'America/New_York'}).format(new Date())
  const upcoming = meetings?.data.filter(([,end]) => end >= today) ?? []
  const next = upcoming[0]
  const near = next && Date.parse(next[0]) - Date.parse(today) <= 86400000
  const tick = assets.find(a => a.symbol === 'BTCUSDT')?.last_candle
  const crypto = assets.filter(a => a.provider === 'Binance')
  const keys = crypto.map(a => a.symbol).join(',')
  useEffect(() => {
    const controller = new AbortController()
    void Promise.all(keys.split(',').filter(Boolean).map(async key => {
      const bars = await api<Bar[]>('/bars?timeframe=1h&limit=120&symbol=' + encodeURIComponent(key),
        {signal:controller.signal}).catch(() => [])
      return [key, closedBars(bars, '1h', Date.now())] as const
    })).then(rows => { if (!controller.signal.aborted) update(Object.fromEntries(rows)) })
    return () => controller.abort()
  },[keys,tick])
  const series = ['NFP','Unemployment','CPI','Core CPI']
  return <>
    <section className="panel desk-row">
      <h2>{t('Pre-news risk shield')}</h2>
      <strong className={near ? 'gold' : ''}>{!meetings ? meetings === null ? t('Unavailable') : '…' :
        !next ? t('Unavailable') : near ? t('Meeting today or tomorrow') : t('Next meeting')}</strong>
      {next && <span>FOMC · {next.join(' → ')} ET</span>}
      <span className="hint">{t('Alert only. Dates are not release times.')}</span>
    </section>
    <div className="desk-lower">
      <section className="panel">
        <div className="panel-heading"><h2>{t('Intermarket checklist')}</h2></div>
        <div className="table-scroll"><table><thead><tr><th>{t('Asset')}</th><th>1h</th><th>RSI</th>
          {crypto.map(c=><th key={c.symbol}>{t('Correlation')} · {c.symbol.replace(/USDT$/,'')}</th>)}</tr></thead>
        <tbody>{crypto.map(a => {
          const bars = history[a.symbol] ?? []
          const x = analyse(bars)
          const live = a.quote && bars.at(-1)?.time === Math.floor(Date.now()/3600000)*3600000-3600000
          return <tr key={a.symbol}><th>{a.symbol}</th><td>{live && x.trend ? t(x.trend) : '—'}</td>
            <td>{live ? format(x.rsi.at(-1)?.value) : '—'}</td>
            {crypto.map(c=>{
              const r=live && c.quote ? correlation(bars,history[c.symbol]??[]) : null
              return <td key={c.symbol} className={r==null||a.symbol===c.symbol?'':r<0?'negative':'positive'}>{format(r,3)}</td>
            })}</tr>
        })}</tbody></table></div>
        <p className="hint p-3">{t('48 aligned hourly log returns. DXY and gold spot are unavailable.')}</p>
      </section>
      <FedNews />
    </div>
    <section className="panel">
      <div className="desk-row"><h2>{t('US macro desk')}</h2>
        <button aria-pressed={calendar} onClick={() => choose(true)}>{t('Calendar')} ({upcoming.length})</button>
        <button aria-pressed={!calendar} onClick={() => choose(false)}>{t('Last five observations')}</button>
        {calendar && <button aria-pressed={past} onClick={()=>toggle(!past)}>{t('Past meetings')}</button>}
      </div>
      {calendar ? <div className="panel-pad">
        {meetings?.data.length ? (past ? meetings.data.filter(([,end])=>end<today).slice(-5).reverse() : upcoming).map(([a,z]) =>
          <p className="py-1" key={a}>FOMC · {a} → {z} ET</p>) : meetings === null ? t('Unavailable') : '…'}
        <a href="https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm" target="_blank" rel="noreferrer">Federal Reserve</a>
        <span className="hint"> · {meetings && timestamp(meetings.checked)} · {t('BLS calendar unavailable')}</span>
      </div> : <>
        <div className="table-scroll"><table><thead><tr><th>{t('Series')}</th>{[1,2,3,4,5].map(n=><th key={n}>#{n}</th>)}</tr></thead>
        <tbody>{series.map(key=><tr key={key}><th>{t(key)}</th>{[0,1,2,3,4].map(i=>{
          const row = bls?.data[key]?.[i]
          return <td key={i}>{row ? <><small>{row.month}</small><br/>{format(row.value,key==='NFP'?0:2)}{key==='NFP'?'K':'%'}</> : '—'}</td>
        })}</tr>)}</tbody></table></div>
        <p className="hint p-3">{bls ? timestamp(bls.checked) : bls === null ? t('Unavailable') : '…'} · {t('BLS adjusted data. Payroll and inflation changes are monthly. Revisions possible.')}</p>
      </>}
    </section>
    <div className="panel panel-pad"><h2>{t('Macro brief')}</h2>
      <p className="hint">{series.map(k => {
        const v=bls?.data[k]?.[0]
        return t(k) + ' ' + (v ? v.month + ' · ' + format(v.value,k==='NFP'?0:2) + (k==='NFP'?'K':'%') : '—')
      }).join('  /  ')}</p></div>
    <Journal assets={assets} initial={symbol}/>
  </>
}
