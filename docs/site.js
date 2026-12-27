const byId = id => document.getElementById(id)
const buttons = document.querySelectorAll('[data-case]')
// Median microseconds from the paired latency trials. Totals are from the separate volume run.
const scenarios = {
  events: [337.3, 83.75, 'Parse per category', 'Parse once per row',
    'Pass on latency. Parsing each event once also cuts p95 from 386.4 to 116.8 µs.'],
  'io-large': [554.7, 269.65, 'Write each record', 'Group up to 128 records',
    'Pass. Grouping records cuts Python write calls from 4,096 to 32. The output stays byte-for-byte identical.'],
  'io-small': [12.4, 11.5, 'Write each record', 'Group up to 128 records',
    'Hold. The median falls, but the p95 interval still allows a 52.2 µs slowdown. The volume run also saw long stalls.'],
  batch: [4243.9, 52.9, 'List scan', 'Build set + probe',
    'Reject under the memory limit. The set saves 4.19 ms per batch, but its 164,136-byte traced peak exceeds 128 KiB.'],
  tiny: [15, 25.7, 'List scan', 'Build set + probe',
    'Reject. Rebuilding the set for one lookup adds 10.7 µs to the median. The scan wins on both latency and traced peak memory.']
}
const totals = {"events":[3469750400,876340900],"io-large":[5839458600,2742029200],"io-small":[2258515900,1884383200],"batch":[27512158800,314847900],"tiny":[154125500,269080600]}
let selected = 'events'
function updateVolume() {
  const n = Number(byId('calls').value)
  const [a, b] = totals[selected]
  const delta = (a - b) / 1e9 * (n / 10000)
  byId('saving').textContent = Math.abs(delta).toLocaleString('en-US', {minimumFractionDigits: 3, maximumFractionDigits: 3}) + ' s ' + (delta >= 0 ? 'saved' : 'added')
  byId('method').textContent = n === 10000
    ? 'Separate timed run · 10,000 calls per method.'
    : 'At the same mean time per call as the 10,000-call run. Workload and concurrency held constant.'
}
byId('calls').addEventListener('change', updateVolume)
for (const button of buttons) {
  button.addEventListener('click', () => {
    selected = button.dataset.case
    const [before, after, a, b, verdict] = scenarios[selected]
    for (const option of buttons) option.setAttribute('aria-pressed', String(option === button))
    const time = x => x.toLocaleString('en-US', {minimumFractionDigits: 1}) + ' µs'
    byId('baseline').textContent = a
    byId('candidate').textContent = b
    byId('scan').textContent = time(before)
    byId('index').textContent = time(after)
    byId('a').style.width = 100 * before / Math.max(before, after) + '%'
    byId('b').style.width = 100 * after / Math.max(before, after) + '%'
    byId('gain').textContent = Math.abs(100 * (after / before - 1)).toFixed(2) + (after > before ? '% more time' : '% less time')
    byId('detail').textContent = verdict
    updateVolume()
  })
}
byId('copy').addEventListener('click', async event => {
  const button = event.currentTarget
  const command = document.querySelector('code')
  try {
    await navigator.clipboard.writeText(command.textContent)
    button.textContent = 'Copied'
  } catch {
    window.getSelection().selectAllChildren(command)
    button.textContent = 'Selected'
  }
  setTimeout(() => { button.textContent = 'Copy' }, 1800)
})
