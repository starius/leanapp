// Progress from one device to another: exports the games' and the course's progress to the app's
// file, empties the storage and imports the file. For ios/tests/shell.py --script, as pages.js.
const sleep = ms => new Promise(r => setTimeout(r, ms))
const until = async (what, f) => {
  for (let i = 0; i < 300; i++) { const x = await f(); if (x) return x; await sleep(100) }
  throw new Error('waited in vain for ' + what + ': ' + document.body.innerText.slice(0, 2000))
}
const go = (step, address) => { state.step = step; setTimeout(() => { location.href = new URL(address, 'leanoffline://app/') }, 300); return { state } }
const button = async name => (await until(name, () => [...document.querySelectorAll('dialog[open] button')].find(b => b.textContent.trim() === name && !b.disabled))).click()
const nng = 'g/leanprover-community/nng4'
const step = state.step ?? 'fill'

if (step === 'fill') {
  const course = await (await fetch('reading/course.json')).json(), lesson = course.chapters[0].lessons[0]
  localStorage.clear()
  localStorage.setItem('game_progress', JSON.stringify({ games: { [nng]: { inventory: ['rfl'], difficulty: 2, readIntro: true,
    data: { Tutorial: { readIntro: true, 1: { proof: ['rfl'], selections: [], completed: true, help: [] } } } } } }))
  localStorage.setItem('lean-reader-v1', JSON.stringify({ format: 'lean-reader', version: 1, courseRevision: 2, language: 'en', size: 'normal', seen: [],
    notes: { [lesson.id]: 'my note: ∀ x₀' }, last: null, lessons: { [lesson.id]: { complete: true, attempts: 1, hints: 0, due: 5, reviews: 1, read: true,
      sessionHints: 0, sessionWrong: false, exercises: Object.fromEntries(lesson.exercises.map(e => [e.id, { complete: true, attempts: 1, hints: 0,
        sessionHints: 0, sessionWrong: false, selected: null, answer: '', checked: null }])) } } }))
  state.lesson = lesson.id
  return go('export', 'index.html?lang=en&progress=export')
}
if (step === 'export') {
  await button('Export')
  await sleep(1000)
  return go('clear', 'index.html?lang=en')
}
if (step === 'clear') {
  const file = JSON.parse(saved[0].text)
  if (file.format !== 'lean-offline-progress' || file.version !== 1) throw new Error('not a progress file: ' + saved[0].text.slice(0, 300))
  state.name = saved[0].name
  localStorage.clear()
  return go('import', 'index.html?lang=en&progress=import')
}
if (step === 'import') {
  const input = await until('the file field', () => document.querySelector('dialog[open] input[type=file]:not([disabled])'))
  const files = new DataTransfer()
  files.items.add(new File([saved[0].text], saved[0].name, { type: 'application/json' }))
  input.files = files.files
  input.dispatchEvent(new Event('change', { bubbles: true }))
  await button('Import')
  await until('the end', () => document.querySelector('dialog[open] [role=status]'))
  const games = JSON.parse(localStorage.getItem('game_progress')).games, reader = JSON.parse(localStorage.getItem('lean-reader-v1'))
  if (!games[nng].data.Tutorial[1].completed || games[nng].data.Tutorial[1].proof[0] !== 'rfl') throw new Error('the game: ' + JSON.stringify(games))
  if (reader.notes[state.lesson] !== 'my note: ∀ x₀' || !reader.lessons[state.lesson].complete) throw new Error('the course: ' + JSON.stringify(reader))
  return { state, result: 'progress exported and imported: ' + state.name }
}
