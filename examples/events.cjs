// A private, deterministic fixture. All inputs are JSON records of integer values.
const assert = require('node:assert/strict')

function repeated(rows) {
  const totals = [0, 0, 0, 0]
  for (let kind = 0; kind < totals.length; kind++) {
    for (const row of rows) {
      const event = JSON.parse(row)
      if (event.kind === kind) totals[kind] += event.value
    }
  }
  return totals
}

function singlePass(rows) {
  const totals = [0, 0, 0, 0]
  for (const row of rows) {
    const {kind, value} = JSON.parse(row)
    if (Number.isInteger(kind) && kind >= 0 && kind < totals.length) totals[kind] += value
  }
  return totals
}

function run(mode) {
  const rows = []
  const expected = [0, 0, 0, 0]
  for (let i = 0; i < 1024; i++) {
    const kind = i % 4
    const value = (i * 313) % 101
    rows.push(JSON.stringify({kind, value, sequence: i}))
    expected[kind] += value
  }
  function observe(method) {
    const start = process.hrtime.bigint()
    const totals = method(rows)
    const elapsed = Number(process.hrtime.bigint() - start)
    assert.deepEqual(totals, expected)
    return elapsed
  }
  if (mode === 'profile') {
    for (let i = 0; i < 1000; i++) observe(repeated)
    return
  }
  for (let i = 0; i < 10; i++) {
    observe(repeated)
    observe(singlePass)
  }
  const volume = mode === 'volume'
  const pairs = []
  for (let i = 0; i < (volume ? 100 : 20); i++) {
    const pair = {id: String(i), order: i % 2 ? 'BA' : 'AB'}
    for (const side of pair.order) {
      const method = side === 'A' ? repeated : singlePass
      const times = Array.from({length: volume ? 100 : 10}, () => observe(method))
      pair[side.toLowerCase()] = volume ? times.reduce((a, b) => a + b, 0) : times
    }
    pairs.push(pair)
  }
  if (volume) {
    console.log(JSON.stringify(pairs))
    return
  }
  const context = {
    scenario: 'events-1024-rows-4-categories',
    platform: [process.platform, process.arch, 'Node', process.version].join(' '),
    mode: 'warm', unit: 'ns', metric: 'latency', better: 'lower'
  }
  console.log(JSON.stringify({
    before: {...context, revision: 'parse per category'},
    after: {...context, revision: 'parse once per row'},
    pairs
  }, null, 2))
}

if (require.main === module) run(process.argv[2])
module.exports = {repeated, singlePass}
