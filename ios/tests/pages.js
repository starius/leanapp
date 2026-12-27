// A walk through the app: a level, the console, a lesson, saving a file. ios/tests/shell.py runs it
// on Linux and the app itself in the simulator (ios/tests/simulator.sh): it is the body of an async
// function that each page runs anew until `result` is there. `state` lasts over the pages; `saved`
// has the files that the pages saved, `copied` the texts that they copied.
// The app's data must be new: a level that is solved already has no input field.
const sleep = ms => new Promise(r => setTimeout(r, ms))
const screenshot = async name => { webkit.messageHandlers.leanOffline.postMessage({ type: 'screenshot', name }); await sleep(2000) }
const until = async (what, f, seconds = 60) => {
  for (let i = 0; i < seconds * 10; i++) { const x = await f(); if (x) return x; await sleep(100) }
  throw new Error('waited in vain for ' + what + ': ' + document.body.innerText.slice(0, 3000))
}
const text = () => document.body.innerText
const visible = e => e && e.offsetParent !== null
const button = label => [...document.querySelectorAll('button, a, [role=button]')].find(b => visible(b) && b.textContent.trim() === label)
const type = (field, value) => {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(field), 'value').set.call(field, value)
  field.dispatchEvent(new Event('input', { bubbles: true }))
}
const equal = (a, b, what) => { if (a !== b) throw new Error(`${what}: ${JSON.stringify(a)} instead of ${JSON.stringify(b)}`) }
const step = state.step ??= 'home'

if (step === 'home') {
  await until('the games', () => text().includes('Natural Number Game'))
  await until('the covers', () => [...document.images].some(i => i.complete && i.naturalWidth))
  await screenshot('1-home')
  if (document.documentElement.scrollWidth > innerWidth) throw new Error('the page is wider than the screen')
  location.hash = '#/g/leanprover-community/nng4/tutorial/1'
  const field = await until('the input', () => [...document.querySelectorAll('textarea, input[type=text], [contenteditable]')].find(visible), 120)
  await until('the goal', () => text().includes('37 * x + q'), 120)
  await screenshot('2-level')
  // Lean's libraries are unpacked first after installing the app
  await until('Lean', () => { const run = document.querySelector('form button'); return run && !run.disabled }, 600)
  field.focus()
  equal(field.getAttribute('autocorrect'), 'off', 'autocorrect')
  type(field, 'rfl')
  await sleep(300)
  field.form ? field.form.requestSubmit() : field.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }))
  await until('the end of the level', () => /Level completed/i.test(text()), 120)
  await screenshot('3-level-done')
  const progress = JSON.parse(localStorage.getItem('game_progress'))
  if (!JSON.stringify(progress).includes('Tutorial')) throw new Error('no progress in the storage')
  state.step = 'console'
  setTimeout(() => { location.href = 'console/index.html' }, 200)
  return { state }
}

if (step === 'console') {
  const input = document.getElementById('input')
  await until('the console', () => document.getElementById('log').innerText.includes('#eval'))
  // the session of an earlier run
  if (visible(document.getElementById('continue'))) document.getElementById('continue').click()
  await until('no older commands', () => !visible(document.getElementById('continue')), 300)
  type(input, '#eval (List.range 11).sum')
  await until('the button', () => !document.getElementById('run').disabled, 300)
  document.getElementById('run').click()
  await until('the answer', () => document.getElementById('log').innerText.includes('55'), 300)
  await screenshot('4-console')
  state.step = 'level-again'
  setTimeout(() => history.back(), 200)
  return { state }
}

if (step === 'level-again') {
  if (!location.hash.includes('/tutorial/1')) throw new Error('not the level: ' + location.hash)
  location.hash = '#/g/leanprover-community/nng4/tutorial/2'
  await until('Lean after the way back', () => {
    const run = document.querySelector('form button')
    return text().includes('2/8') && run && !run.disabled
  }, 300)
  state.step = 'lesson'
  setTimeout(() => { location.href = 'reading/index.html' }, 200)
  return { state }
}

if (step === 'lesson') {
  await until('the course', () => document.querySelectorAll('#app button, #app a').length > 5)
  await screenshot('5-course')
  state.step = 'back'
  setTimeout(() => { location.href = '../index.html' }, 200)
  return { state }
}

if (step === 'back') {
  await until('the games', () => text().includes('Natural Number Game'))
  // saving a file, as the pages do it
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob(['content'])); link.download = 'file.json'
  link.click(); URL.revokeObjectURL(link.href)
  await navigator.clipboard.writeText('copied text')
  await sleep(300)
  state.step = 'end'
  setTimeout(() => location.reload(), 200)
  return { state }
}

if (step === 'end') {
  equal(saved.map(file => `${file.name}: ${file.text}`).join(), 'file.json: content', 'saved files')
  equal(copied.at(-1), 'copied text', 'clipboard')
  return { state, result: 'all pages work' }
}
