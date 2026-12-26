import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { thai } from './thai'

type Language = 'th' | 'en'
type Values = Record<string, string | number>
const storageKey = 'paper-desk-language'

function initialLanguage(): Language {
  const lang=new URLSearchParams(location.search).get('lang')
  if(lang==='th'||lang==='en')return lang
  try {
    return localStorage.getItem(storageKey) === 'en' ? 'en' : 'th'
  } catch {
    return 'th'
  }
}

function makeLocale(language: Language) {
  const locale = language === 'th' ? 'th-TH' : 'en-US'
  function t(message: string, values: Values = {}) {
    return (language === 'th' && Object.hasOwn(thai, message) ? thai[message] : message)
      .replace(/\{(\w+)\}/g, (match, key: string) => String(values[key] ?? match))
  }
  const numbers = new Map<number, Intl.NumberFormat>()
  const dates = new Intl.DateTimeFormat(locale, { dateStyle: 'short', timeStyle: 'medium', calendar: 'gregory' })
  function format(value: number | null | undefined, digits = 2) {
    if (value == null) return '—'
    if (!numbers.has(digits)) numbers.set(digits, new Intl.NumberFormat(locale, {
      minimumFractionDigits: digits, maximumFractionDigits: digits,
    }))
    return numbers.get(digits)!.format(value)
  }
  function status(message: string) {
    if (language === 'en') return message
    const code = message.match(/^(Provider access unavailable|IEX access unavailable) \((?:code )?(\d+)\)$/)
    return code ? t('{source} (code {code})', { source: t(code[1]), code: code[2] }) : t(message)
  }
  function error(message: string) {
    if (language === 'en') return message
    const line = message.match(/^Invalid candle at CSV line (\d+)\. Use ascending UTC epoch milliseconds\.$/)
    if (line) return t('Invalid candle at CSV line {line}. Use ascending UTC epoch milliseconds.', { line: line[1] })
    const swingLine = message.match(/^Invalid swing candle at CSV line (\d+)\.$/)
    if (swingLine) return t('Invalid swing candle at CSV line {line}.', { line: swingLine[1] })
    const capital = message.match(/^Insufficient unallocated (USD|USDT) to reduce capital\.$/)
    if (capital) return t('Insufficient unallocated {currency} to reduce capital.', { currency: capital[1] })
    const failed = message.match(/^Request failed \((\d+)\)$/)
    if (failed) return t('Request failed ({code})', { code: failed[1] })
    return Object.hasOwn(thai, message) ? thai[message] : t('Request failed. Check your input and try again.')
  }
  return { locale, t, format, status, error, timestamp: (time: number) => dates.format(time) }
}

const LocaleContext = createContext({ ...makeLocale('th'), language: 'th' as Language, setLanguage: (_language: Language) => {} })

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState(initialLanguage)
  useEffect(()=>{
    if(window.parent===window)return
    function receive(e:MessageEvent){
      if(e.source!==window.parent||e.origin!=='http://127.0.0.1:8791')return
      const lang=e.data?.paperLanguage
      if(lang==='th'||lang==='en')setLanguage(lang)
    }
    window.addEventListener('message',receive)
    window.parent.postMessage({paperReady:true},'http://127.0.0.1:8791')
    return ()=>window.removeEventListener('message',receive)
  },[])
  const value = useMemo(() => ({ ...makeLocale(language), language, setLanguage:(next:Language)=>{
    setLanguage(next)
    if(window.parent!==window)window.parent.postMessage({paperPrefer:next},'http://127.0.0.1:8791')
  }}), [language])
  useEffect(() => {
    document.documentElement.lang = language
    document.title = value.t('Paper Desk | Local trading terminal')
    try { localStorage.setItem(storageKey, language) } catch { /* The active tab can still use its language. */ }
  }, [language, value])
  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>
}

export const useLocale = () => useContext(LocaleContext)
