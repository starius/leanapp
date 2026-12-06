// Lean's Unicode abbreviations in a textarea (`\to` becomes `→`), with vscode-lean4's
// `AbbreviationRewriter` (@leanprover/unicode-input, Apache-2.0) and its table. The rewriter
// works on offsets: this adapter tells it each change of the text and of the cursor, and applies
// its replacements to the textarea.

import { AbbreviationProvider, AbbreviationRewriter, Range } from '@leanprover/unicode-input'

const config = {
  abbreviationCharacter: '\\',
  customTranslations: {},
  // replaced as soon as the abbreviation is complete and no longer one is possible
  eagerReplacementEnabled: true,
}
const provider = new AbbreviationProvider(config)

/**
 * The change that turns `before` into `after`: the common start and end are left out. The
 * end is taken from behind the cursor first, which tells where a character typed among equal
 * ones went.
 */
export function changeBetween(before, after, cursor) {
  let end = 0
  const maxEnd = Math.min(before.length, after.length - cursor)
  while (end < maxEnd && before[before.length - 1 - end] === after[after.length - 1 - end]) end++
  let start = 0
  const maxStart = Math.min(before.length, after.length) - end
  while (start < maxStart && before[start] === after[start]) start++
  return { range: new Range(start, before.length - end - start), newText: after.slice(start, after.length - end) }
}

/**
 * The change `change` as a keyboard types it: a `\` that comes with other text (a word a
 * keyboard composes, e.g. `\t`) is inserted alone, the rewriter tracks an abbreviation only then.
 * The changes apply one after another.
 */
export function typedChanges(change) {
  const { offset, length } = change.range
  const text = change.newText
  const k = text.indexOf(config.abbreviationCharacter)
  if (k < 0 || text === config.abbreviationCharacter) return [change]
  const out = []
  if (length > 0 || k > 0) out.push({ range: new Range(offset, length), newText: text.slice(0, k) })
  out.push({ range: new Range(offset + k, 0), newText: config.abbreviationCharacter })
  const rest = text.slice(k + 1)
  if (rest) out.push(...typedChanges({ range: new Range(offset + k + 1, 0), newText: rest }))
  return out
}

/**
 * The symbols for the abbreviation being typed (without `\`): at most `count`, in the
 * provider's order (shortest abbreviation first, then the table's), so the first is the
 * replacement
 */
export function candidates(typed, count) {
  const table = provider.getSymbolsByAbbreviation()
  const names = Object.keys(table)
    .filter(a => a.startsWith(typed))
    .sort((a, b) => a.length - b.length)
  const out = new Map()
  for (const a of names) {
    if (!out.has(table[a])) out.set(table[a], a)
    if (out.size >= count) break
  }
  return [...out].map(([symbol, abbreviation]) => ({ symbol, abbreviation }))
}

export class AbbreviationInput {
  /** `onChange()` after every change of the text, also by a replacement */
  constructor(textarea, onChange) {
    this.textarea = textarea
    this.onChange = onChange
    this.known = textarea.value
    this.composing = false
    this.rewriter = new AbbreviationRewriter(config, provider, this)
    textarea.addEventListener('input', () => this.input())
    textarea.addEventListener('compositionstart', () => {
      this.composing = true
    })
    textarea.addEventListener('compositionend', () => {
      this.composing = false
      this.input()
    })
    // moving the cursor out of an abbreviation replaces it
    document.addEventListener('selectionchange', () => {
      if (document.activeElement === textarea) this.select()
    })
  }

  input() {
    const ta = this.textarea
    if (ta.value !== this.known) {
      const change = changeBetween(this.known, ta.value, ta.selectionEnd)
      this.known = ta.value
      // a keyboard's word: as typed (a paste is not, as in VS Code)
      for (const c of this.composing ? typedChanges(change) : [change]) this.rewriter.changeInput([c])
    }
    // a replacement during composition would break the keyboard's input method
    if (!this.composing) void this.rewriter.triggerAbbreviationReplacement()
    this.onChange()
  }

  select() {
    if (this.composing || this.textarea.value !== this.known) return
    void this.rewriter.changeSelections(this.collectSelections())
    this.onChange()
  }

  /** The text was set from outside (history, a returned command): forget the abbreviations */
  set(text) {
    this.textarea.value = text
    this.known = text
    this.rewriter.resetTrackedAbbreviations()
    this.onChange()
  }

  /** The abbreviation being typed, without `\`, if any */
  typed() {
    for (const a of this.rewriter.getTrackedAbbreviations()) if (!a.finished) return a
    return undefined
  }

  /** Completes the abbreviation being typed to `abbreviation`, and replaces it */
  async complete(abbreviation) {
    const a = this.typed()
    if (!a) return
    const end = a.range.offset + a.range.length
    this.textarea.setRangeText(abbreviation.slice(a.abbreviation.length), end, end, 'end')
    this.input()
    await this.rewriter.replaceAllTrackedAbbreviations()
    this.onChange()
    this.textarea.focus()
  }

  /** Replaces every abbreviation still being typed (before Run); the text */
  async finish() {
    await this.rewriter.replaceAllTrackedAbbreviations()
    return this.textarea.value
  }

  // ---- AbbreviationTextSource ----

  replaceAbbreviations(changes) {
    const ta = this.textarea
    // the last first, so that the offsets of the others stay valid
    for (const c of [...changes].sort((x, y) => y.range.offset - x.range.offset)) {
      ta.setRangeText(c.newText, c.range.offset, c.range.offset + c.range.length, 'preserve')
    }
    this.known = ta.value
    this.rewriter.changeInput(changes)
    this.onChange()
    return Promise.resolve(true)
  }

  selectionMoveMode() {
    return { kind: 'MoveAllSelections' }
  }

  collectSelections() {
    const { selectionStart, selectionEnd } = this.textarea
    return [new Range(selectionStart, selectionEnd - selectionStart)]
  }

  setSelections(selections) {
    const s = selections[0]
    if (s) this.textarea.setSelectionRange(s.offset, s.offset + s.length)
  }
}
