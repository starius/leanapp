"""The Lean code that the app's console runs for each excerpt of the course.

An excerpt is often not a program of its own: it uses what earlier lessons define, or it is a type,
a goal or a part of a definition. `add_code` gives each one its `run`:
  {"needs": [LESSON, …],   the lessons whose definitions come before it, in the course's order
   "code": "…",            the code if it is not the excerpt itself, e.g. `#check (Nat → Bool)`
   "header": "import …"}   only if the code needs imports
and the course its `setups`, what the console gets of each of these lessons: definitions and
theorems, without examples and commands that print. tests/native.py runs all of them.
"""
import re
from textwrap import indent

import course

LESSONS = {l['id']: l for c in course.CHAPTERS for l in c['lessons']}
WORLD_OF = {l['id']: c['world'] for c in course.CHAPTERS for l in c['lessons']}
TERMS = {t['id']: t['example'] for t in course.INVENTORY}
SEQUENTIAL = {'specifications', 'systems', 'audits'}

# Accepted code answers of the sequential worlds, in a context that fixes
# their meaning. A long form must be the same claim as the short one.
FRAGMENTS = {
    'record-update/fill': 'example : ({}).lit = false ∧ ({}).reading = 7 := ⟨rfl, rfl⟩',
    'binder-kinds/choose-code': 'example (ok : Nat → Prop) {} : ok 3 := h',
    'signature/choose-code': '{}',
    'names/two-witnesses': 'example : {} := ⟨fun _ => 0, 1, fun _ => Nat.one_pos⟩',
    'grouping/choose-code': 'example (P Q R S T : Prop) : ({}) = (P ∧ Q ∨ R → S → T) := rfl',
    'conditional-witness/choose-code': 'example {} : ∃ a b : Nat, a < 6 ∧ b < 6 ∧ a + b = 6 := splitLarge 6 h',
    'pairs/choose-code': 'example : {} = 5 := rfl',
    'dot-calls/choose-code': 'example : {} = [3, 1].map bump := rfl',
    'nested-update/choose-code': 'example (d : Dial) (lit : Bool) : {} = setLight d lit := rfl',
    'law-field/fill': 'example (c : Catalogue) (h : c.allows 4) : 4 ∈ c.entries := {}',
    'build-record/choose-code': 'example : ({{ firstThree with {}, sound := firstThree.sound }} : Catalogue) = firstThree := rfl',
    'build-record/look-inside': '{}',
    'hidden-restriction/fill': 'example (b : Booking) : b.seat.val ∈ b.book.entries := {}',
    'bounded/choose-code': 'example (xs : List Nat) : ({}) = (∃ x ∈ xs, x < 10) := rfl',
    'nobody/choose-code': 'example : ({}) = (12 ∉ [4, 7]) := rfl',
    'option-member/choose-code': 'example (xs : List Nat) (h : {}) : xs ≠ [] ∧ FirstSmall xs := by\n'
                                 '  obtain ⟨x, hx, small⟩ := h\n  cases xs <;> simp_all [FirstSmall]',
    'indexing/fill': 'example : {} := rfl',
    'prefix/growth': 'example (old now : List Nat) (h : {}) : old.length < now.length :=\n'
                     '  Nat.lt_of_le_of_ne h.1.length_le fun e => h.2 (h.1.eq_of_length e)',
    'predicate-cases/choose-code': 'example : ({}) = Permitted 4 (.dot 3) := rfl',
    'bind-cases/choose-code': 'example (xs : List Nat) (i : Nat) (h : {}) : safeGet xs i = 0 := dite_eq_right h',
    'short-functions/choose-code': 'example : ({}) = (fun n : Nat => (· ≥ 5) n) := rfl',
    'transform/fill': 'example : {} = [6, 8] := rfl',
    'slices/fill': 'example (xs : List Nat) : {} := List.take_append_drop 2 xs',
    'windows/choose-code': '#check fun part : List Nat => {}',
    'reachability/safety': 'example : {} := by\n  intro b h\n  induction h with\n  | refl => decide\n'
                           '  | tail _ last ih => unfold Step at last; omega',
    'partial-promise/choose-code': 'example (look : Lookup) (P : Nat → Prop) (h : {}) : WhenOk look P ∧ AlwaysOk look :=\n'
                                   '  ⟨fun i n e => by obtain ⟨m, ok, p⟩ := h i; simp_all,\n'
                                   '    fun i => (h i).elim fun n p => ⟨some n, p.1⟩⟩',
    'byte-value/choose-code': 'example (n : UInt8) {} : n.toNat < 255 := by\n'
                              '  have := UInt8.lt_iff_toNat_lt.mp h; have := limit.toNat_lt; omega',
    'checked-add/choose-code': 'example (x y : U8) {} : ∃ z, addChecked x y = .ok z := ⟨_, dite_eq_left h⟩',
    'arithmetic/fill': 'example : {} := rfl',
    'navigation/one-rule': '{}',
    'outbox-cases/choose-code': '#check fun (queue : List Nat) (log : List Attempt) => {}',
}
def as_command(code):
    if code.startswith(('#', 'example ', 'def ', 'theorem ', 'structure ', 'inductive ',
                        'opaque ', 'axiom ', 'section\n', 'namespace ', 'abbrev ', '@[')):
        return code
    return '#check (' + code + ')'


def in_context(key, code):
    """Turn short learner fragments into declarations without changing them."""
    if key == 'hypothesis':
        return f'example (n : Nat) {code} : n < 4 := h'
    if key in {'implication', 'both', 'either', 'negation'}:
        return f'#check (fun (n : Nat) => {code})'
    if key == 'matching':
        return 'def unwrap (a : Option Nat) := match a with\n| none => 0\n' + code
    if key == 'first-entry':
        return 'def dropOne (a : List Nat) := match a with\n| [] => []\n' + code
    if key == 'instances':
        return f'def defaultOf (α : Type) {code} : α := default'
    if key == 'covered':
        return f'example (w : Wallet) (cost : Nat) {code} : ¬ (cost ≤ w.credit) := h'
    if key == 'goal-view':
        return ('set_option linter.unusedVariables false in\n'
                'example (n : Nat) (lo : 1 ≤ n) (hi : n < 8) : n < 8 := by\n'
                '  trace_state\n  ' + code)
    if key == 'split-goals':
        return 'example (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q := by\n' + indent(code, '  ')
    if key == 'rewrite':
        return ('example (a b : Nat) (h : a = b) (ha : a < 9) : b < 9 := by\n'
                '  ' + code + '\n  exact ha')
    return as_command(code)


def inventory_example(key, code):
    if key == 'import':
        assert code == 'import Std'
        return '-- This import appears at the top of this file.'
    if key == 'let':
        return '#check (\n' + indent(code, '  ') + ')'
    if key == 'equality':
        return LESSONS['parameter']['code'] + '\n' + as_command(code)
    if key == 'hypothesis':
        return f'example {code} : n = 3 := h'
    if key == 'implies':
        return f'#check (fun (a b c : Nat) => {code})'
    if key in {'and', 'or', 'not', 'iff'}:
        return f'#check (fun (n : Nat) => {code})'
    if key == 'match':
        return 'def unwrap (item : Option Nat) : Nat :=\n' + indent(code, '  ')
    if key == 'wildcard':
        return 'def first (a : List Nat) : Option Nat := match a with\n| [] => none\n' + code
    if key == 'recursion':
        return 'def countItems (a : List Nat) : Nat := match a with\n| [] => 0\n' + code
    if key == 'field':
        return TERMS['structure'] + '\n' + f'#check (fun (p : Point) => {code})'
    if key == 'axiom':
        return TERMS['opaque'] + '\n' + code
    if key == 'if-proof':
        return f'example (P : Prop) [Decidable P] (h : P) : (if P then 1 else 0) = 1 := {code}'
    if key == 'goal':
        return 'example (n : Nat) (h : n = 2) : n = 2 := by\n  trace_state\n  exact h'
    if key == 'constructor':
        return 'example (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q := by\n' + indent(code, '  ')
    return as_command(code)


# Excerpts that are not run as they stand (see `in_context` and `inventory_example` for others)
GOAL_VIEW = 'example (n : Nat) (lo : 1 ≤ n) (hi : n < 8) : n < 8 := by\n  trace_state\n  exact hi'
# in the notation of libraries that the app has no part of
UNAVAILABLE = {'imported-scalars', 'imported-results'}
HEADERS = {
    'finite-count': 'import Mathlib.Data.Finset.Card\nimport Mathlib.Logic.Relation',
    'qualified': 'import Std',
    'import': 'import Std',
}
COMMAND = re.compile(
    r'@\[|#|(def|theorem|structure|inductive|abbrev|axiom|opaque|class|instance|example|namespace|'
    r'section|end|open|variable|set_option|attribute|noncomputable|mutual|deriving)\b')
DECLARATION = re.compile(
    r'(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+)?'
    r'(?:def|theorem|structure|inductive|abbrev|axiom|opaque|class)\s+([^\s:({\[]+)')
NAME = re.compile(r"[^\W\d][\w'!?₀-₉]*(?:\.[^\W\d][\w'!?₀-₉]*)*")


def commands(source):
    """The commands of `source`; `set_option … in` stays with the command after it"""
    parts = []
    for line in source.split('\n'):
        joined = parts and parts[-1].rstrip().endswith(' in')
        if not parts or (COMMAND.match(line) and not joined):
            parts.append(line)
        else:
            parts[-1] += '\n' + line
    return [p.strip('\n') for p in parts if p.strip()]


def definitions(source):
    """What later code can use of `source`: no examples, and nothing that prints"""
    return '\n\n'.join(c for c in commands(source)
                       if not re.match(r'#|--|example\b|set_option .* in\n', c))


SETUPS = {}
for entry in course.COMPANION:
    key, _, source = entry.partition('\n')
    SETUPS[key.removeprefix('-- ')] = definitions(source)


def declared(source):
    names, spaces = set(), []
    for command in commands(source):
        word, _, name = command.partition(' ')
        if word == 'namespace':
            spaces.append(name.strip())
        elif word == 'end' and name.strip() in spaces:
            spaces.pop()
        elif m := DECLARATION.match(command):
            names.add('.'.join(spaces + [m.group(1)]))
    return names


DECLARED = {key: declared(text) for key, text in SETUPS.items()}


def needs(code, lessons):
    """Those of `lessons` whose definitions `code` uses, directly or through one another"""
    found, todo = set(), [code]
    while todo:
        used = set()
        for name in NAME.findall(todo.pop()):
            parts = name.split('.')
            # `Bus.fare`, its namespace, and a function called on a value, `purse.spend`
            used |= {'.'.join(parts[:i + 1]) for i in range(len(parts))} | {'.' + parts[-1]}
        for key in lessons:
            if key not in found and any(d in used or '.' + d.rpartition('.')[2] in used and '.' in d
                                        for d in DECLARED[key]):
                found.add(key)
                todo.append(SETUPS[key])
    return [key for key in lessons if key in found]


def run(excerpt, code, lessons, header=None):
    row = {'needs': needs(code, lessons)}
    if header:
        row['header'] = header
        code = code.removeprefix(header).strip('\n')
    if code != excerpt:
        row['code'] = code
    return row


def answer_code(key, exercise):
    """The accepted code answer of an exercise in a context that gives it its meaning, or None"""
    if exercise['kind'] == 'fill':
        fragment = exercise['template'].replace('___', exercise['accepted'][0])
    elif exercise['kind'] == 'code-choice':
        fragment = exercise['options'][exercise['correct']]['text']['en']
    else:
        return None
    return placed(key, exercise['id'], fragment)


def placed(key, exercise, fragment):
    if WORLD_OF[key] not in SEQUENTIAL:
        return in_context(key, fragment)
    context = FRAGMENTS[f'{key}/{exercise}']
    return context.replace('{{', '\0').replace('{}', fragment).replace('\0', '{').replace('}}', '}')


def add_code(data):
    """Add `run` to the excerpts of the course `data`, and their `setups`"""
    order = list(LESSONS)
    used = set()

    def add(row, field, *args):
        row[field] = run(*args)
        used.update(row[field]['needs'])

    for chapter in data['chapters']:
        for lesson in chapter['lessons']:
            key = lesson['id']
            if key in UNAVAILABLE:
                continue
            before = order[:order.index(key)]
            code = lesson['code']
            if key == 'goal-view':
                code = GOAL_VIEW
            elif lesson.get('proof'):
                add(lesson, 'runProof', '', code + '\n' + lesson['proof'], before)
                code += '\n  sorry'
            add(lesson, 'run', lesson['code'], code, before, HEADERS.get(key))
            for exercise in lesson['exercises']:
                answer = answer_code(key, exercise)
                if answer:
                    add(exercise, 'run', '', answer, before + [key])
    for term in data['inventory']:
        key, example = term['id'], term['example']
        code = inventory_example(key, example)
        if key == 'import':
            code = '#check Std.HashMap'
        elif key == 'equality':
            code = as_command(example)  # with `bump` from its lesson
        add(term, 'run', example, code, ['parameter'] if key == 'equality' else [], HEADERS.get(key))
    data['setups'] = {key: SETUPS[key] for key in order if key in used}
