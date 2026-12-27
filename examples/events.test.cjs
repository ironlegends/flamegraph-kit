const test = require('node:test')
const assert = require('node:assert/strict')
const { repeated, singlePass } = require('./events.cjs')

test('empty input, repeated rows and unrelated categories', () => {
  for (const summarize of [repeated, singlePass]) {
    assert.deepEqual(summarize([]), [0, 0, 0, 0])
    const rows = [0, 3, 3, 8, 1].map(kind => JSON.stringify({kind, value: 2}))
    assert.deepEqual(summarize(rows), [2, 2, 0, 4])
    assert.throws(() => summarize(['bad']), SyntaxError)
  }
})
