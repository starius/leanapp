// For ios/tests/shell.py --script, twice with --start leanoffline://app/reading/index.html: the
// second time after deleting DATA/webkit, as iOS may do. The course's page then has its notes again.
const key = 'lean-offline-test'
const note = 'note "1" \u2028 ₀'
if (state.left) return { state, result: 'kept for the next start' }
if (localStorage.getItem(key)) {
  if (localStorage.getItem(key) !== note) throw new Error('changed: ' + localStorage.getItem(key))
  return { state, result: 'the storage is back' }
}
localStorage.setItem(key, note)
state.left = true
setTimeout(() => { location.href = '../index.html' }, 500)
return { state }
