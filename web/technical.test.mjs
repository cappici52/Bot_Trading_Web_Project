import test from 'node:test'
import assert from 'node:assert/strict'
import { analyse, closedBars } from './src/technical.ts'

const rows = Array.from({length: 90}, (_, i) => ({time: i * 60000, open: i, low: i, high: i + 2, close: i + 1, volume: 2}))
test('groups complete UTC buckets and ignores the open minute', () => {
  assert.deepEqual(closedBars(rows, '5m', 599999), [{time: 0, open: 0, high: 6, low: 0, close: 5, volume: 10}])
  assert.equal(closedBars(rows, '15m', 900000).length, 1)
  assert.equal(closedBars(rows.filter((_, i) => i !== 82), '15m', 90 * 60000).length, 0)
})
test('Wilder smoothing, trend, 20-bar levels and insufficient history', () => {
  const a = analyse(rows)
  assert.equal(a.rsi[0].time, 14 * 60000)
  assert.equal(a.rsi[0].value, 100)
  assert.ok(Math.abs(a.atr - 2) < 1e-8)
  assert.equal(a.trend, 'Bullish')
  assert.equal(a.support, 70)
  assert.equal(a.resistance, 91)
  assert.equal(analyse(rows.slice(0, 14)).atr, null)
  assert.equal(analyse([]).trend, null)
})
