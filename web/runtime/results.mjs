import { textsFor } from './strings.mjs'

/**
 * Match the Android fallback when Lean loses an error during ambiguous tactic parsing; its
 * message is in the client's `language`.
 */
export function normalizeResult(result, tactics, language) {
  const steps = result.steps || []
  for (const step of steps) {
    const seen = new Set()
    step.diagnostics = (step.diagnostics || []).filter(d => {
      const key = JSON.stringify([d.severity, d.message, d.line, d.character])
      if (seen.has(key)) return false
      seen.add(key); return true
    })
  }
  if (steps.length < 2 || !result.completedWithWarnings || !steps.at(-1).goals?.length ||
      steps.some(s => s.diagnostics.some(d => d.severity === 1))) return result
  if (!tactics.some(writesSorry)) {
    for (const step of steps) step.diagnostics = step.diagnostics.filter(d => d.severity !== 2 || !d.message.startsWith('declaration uses `sorry`'))
  }
  steps.at(-1).diagnostics.push({ severity: 1, line: steps.slice(1, -1).reduce((n, s) => n + s.tactic.split('\n').length, 0), character: 0,
    message: textsFor(language).checkStopped })
  result.completed = false; result.completedWithWarnings = false
  return result
}
export function writesSorry(text) {
  let code = '', i = 0, depth = 0
  while (i < text.length) {
    if (text.slice(i, i + 2) === '/-') { depth++; i += 2; continue }
    if (depth && text.slice(i, i + 2) === '-/') { depth--; i += 2; code += ' '; continue }
    if (depth) { i++; continue }
    if (text.slice(i, i + 2) === '--') { while (i < text.length && text[i] !== '\n') i++; continue }
    if (text[i] === '"') {
      i++
      while (i < text.length && text[i] !== '"') i += text[i] === '\\' ? 2 : 1
      i++; code += ' '; continue
    }
    code += text[i++]
  }
  return /(?<![\p{L}\p{N}_'!?.])(sorry|admit)(?![\p{L}\p{N}_'!?.])/u.test(code)
}
