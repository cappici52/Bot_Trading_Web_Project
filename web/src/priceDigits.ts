export function priceDigits(symbol:string) {
  const pair = symbol.split(' ')[0]
  if (pair==='DOGEUSDT') return 5
  if (/^(XRP|ADA|FIL|TRX|XLM)USDT$/.test(pair)) return 4
  if (/^(LINK|AVAX|DOT|NEAR|ATOM|UNI)USDT$/.test(pair)) return 3
  return 2
}
