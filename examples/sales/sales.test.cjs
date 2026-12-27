const {test}=require('node:test')
const assert=require('node:assert/strict')
const {fixture,buildReport}=require('./sales.cjs')
test('180 identical invoices, checked against fixture totals',()=>{
 const {rows,prices,want}=fixture()
 for(const side of [true,false]){
   assert.equal(buildReport(rows,prices,side),want)
   assert.equal(want.split('\n').length,181)
 }
})
test('CSV quotes, rounding, repeated item, fresh prices and missing records',()=>{
 const prices=[{sku:8,cents:150}]
 const rows=JSON.stringify([{id:4,name:' A "B", C ',lines:[[8,2],[8,1]]}])
 for(const side of [false,true]){
   prices[0].cents=150
   assert.equal(buildReport(rows,prices,side),'order,customer,subtotal,tax,total\n4,"A ""B"", C",4.50,0.45,4.95')
   prices[0].cents=155
   assert.equal(buildReport(rows,prices,side),'order,customer,subtotal,tax,total\n4,"A ""B"", C",4.65,0.47,5.12')
   assert.equal(buildReport('[]',prices,side),'order,customer,subtotal,tax,total')
   assert.throws(()=>buildReport(rows,[],side),/product/)
   assert.throws(()=>buildReport('[{}]',prices,side),/order/)
 }
})

test('Recorded paired blocks agree with the published totals', () => {
  for (const [file, count] of [['report-aa', 10], ['report', 100]]) {
    const {pairs, before, after} = require('./' + file + '.json')
    assert.equal(before.revision, 'scan')
    assert.equal(after.revision, count === 10 ? 'scan' : 'index')
    assert.equal(pairs.length, count)
    for (const [i, pair] of pairs.entries()) {
      assert.deepEqual(Object.keys(pair).sort(), ['a', 'b', 'id', 'order'])
      assert.equal(pair.id, String(i))
      assert.equal(pair.order, i % 2 ? 'BA' : 'AB')
      for (const values of [pair.a, pair.b]) {
        assert.equal(values.length, 100)
        assert(values.every(n => Number.isSafeInteger(n) && n > 0))
      }
    }
    if (file === 'report') {
      const seconds = ['a', 'b'].map(side =>
        pairs.flatMap(pair => pair[side]).reduce((sum, ns) => sum + ns, 0) / 1e9)
      assert.deepEqual(seconds, require('./profile.json').totals)
    }
  }
})

test('CPU sample counts and widths fit their callers in both captures', () => {
  const {nodes} = require('./profile.json')
  assert.equal(nodes[0].label, 'buildReport')
  assert.deepEqual(nodes[0].samples, [8470, 5230])
  for (const [i, node] of nodes.entries()) {
    assert.equal(node.id, i)
    assert.equal(node.depth, i ? nodes[node.parent].depth + 1 : 0)
    assert(i ? node.parent >= 0 && node.parent < i : node.parent === -1)
    const children = nodes.filter(child => child.parent === i)
    for (const side of [0, 1]) {
      const count = node.samples[side]
      assert(Number.isSafeInteger(count) && count >= 0)
      assert.equal(node.width[side], count / nodes[0].samples[side])
      let cursor = node.left[side]
      for (const child of children) {
        assert.equal(child.left[side], cursor)
        cursor += child.width[side]
      }
      assert(children.reduce((sum, child) => sum + child.samples[side], 0) <= count)
    }
  }
})
