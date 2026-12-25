/-
Proofs of the answers graded in worlds 2 to 4 of the reader.

The native test appends this file to the companion, inside its namespace.
A "lessons" line names the lessons whose questions the proofs support.
They are not shown to learners.
-/

-- lessons: signature navigation
section
variable (n limit : Nat) (law : n < limit) (_unused : n = 3)
include law
theorem usesLaw : n ≤ limit := Nat.le_of_lt law
end
example : ∀ n limit : Nat, n < limit → n ≤ limit := usesLaw

-- lessons: names
example : ∃ d₀ d d' : Dial, d.reading = d₀.reading ∧ d'.reading = d.reading ∧ d' ≠ d :=
  ⟨dark, dark, shining, rfl, rfl, by simp [dark, shining]⟩
example (R : Nat → Nat → Prop) (S : Nat → Prop) (h : ∀ {i j}, R i j → S j) : ∀ i j, R i j → S j :=
  fun _ _ r => h r

-- lessons: law-record
def twoEights : Catalogue := ⟨[8, 8], fun _ => False, fun _ h => h.elim⟩
example : ¬ ∀ n, n ∈ twoEights.entries → twoEights.allows n := fun h => h 8 (by decide)
example : ¬ twoEights.entries.Nodup := by decide

-- lessons: bounded nobody
example : AllSmall [] ∧ ¬ SomeSmall [] := by unfold AllSmall SomeSmall; decide
example : ¬ NoneBig [4, 12] ∧ NotAllSmall [4, 12] ∧ NoneBig [] ∧ ¬ NotAllSmall [] ∧ 12 ∉ [4, 7] := by
  unfold NoneBig NotAllSmall; decide

-- lessons: option-member
example : ¬ FirstSmall [12, 4] ∧ FirstSmall [4, 12] ∧ FirstSmall [] := by simp [FirstSmall]

-- lessons: indexing
example : Located [6, 9] 9 := ⟨1, by decide, rfl⟩

-- lessons: earlier
example : EarlierSmaller [2, 5, 9] ∧ ¬ EarlierSmaller [2, 2] ∧ EarlierSmaller [] ∧ EarlierSmaller [3] ∧
    ¬ EarlierSmaller [2, 9, 5] := by unfold EarlierSmaller; decide

-- lessons: list-order
example : [2, 2] ⊆ [2] ∧ ¬ (∀ a ∈ [2, 2], [2, 2].count a ≤ [2].count a) := by decide
example : (∀ a, [3, 2].count a ≤ [2, 3, 4].count a) ∧ ¬ [3, 2].Sublist [2, 3, 4] := by
  constructor
  · intro a; simp only [List.count_cons, List.count_nil]; omega
  · decide
example : [2, 4].Sublist [2, 3, 4] ∧ [4, 4].Sublist [4, 5, 4] ∧ ¬ [5, 4, 4].Sublist [4, 5, 4] := by decide
example : [5, 4, 4].Perm [4, 5, 4] := by decide

-- lessons: prefix
example : [2, 3] <+: [2, 3, 4] ∧ ¬ [2, 3] <:+ [2, 3, 4] ∧ [3, 4] <:+ [2, 3, 4] ∧ ¬ [3, 4] <+: [2, 3, 4] := by decide
example : ¬ [2, 4] <+: [2, 3, 4] ∧ ¬ [2, 4] <:+ [2, 3, 4] ∧ [4] <:+ [2, 3, 4] ∧ ¬ [4] <+: [2, 3, 4] := by decide
example : ¬ [3] <+: [2, 3, 4] ∧ ¬ [3] <:+ [2, 3, 4] := by decide

-- lessons: predicate-cases bind-cases short-functions slices
example : (∀ l, Permitted l .gap ∧ Permitted l .edge ∧ ¬ Permitted l (.note 1 2)) ∧ ¬ Permitted 0 (.dot 0) ∧ Permitted 1 (.dot 0) :=
  ⟨fun _ => ⟨trivial, trivial, id⟩, Nat.lt_irrefl 0, Nat.zero_lt_one⟩
example : total none (some 4) = 0 := rfl
example : ¬ (([dark, shining].map (·.reading)).Nodup) ∧ dark ≠ shining := by simp [dark, shining]
example (xs : List Nat) : xs.take 2 ++ xs.drop 2 = xs := List.take_append_drop 2 xs
example : [7, 8].drop 2 = [] ∧ [7, 8].take 5 = [7, 8] ∧ List.range 0 = [] ∧ [7, 8].eraseIdx 5 = [7, 8] := by decide

-- lessons: relation
example : Step 2 1 2 ∧ ¬ Step 2 2 3 ∧ Step 2 2 2 ∧ ¬ Step 2 0 2 ∧ ¬ Step 2 2 1 := by unfold Step; decide

-- lessons: derivation walk-rules
example : Walk 2 [1] 1 := .advance .start (by decide)
example : Walk 2 [0, 0] 0 := .pause (.pause .start)
example : Walk 2 [1, 0] 1 := .advance (.pause .start) (by decide)
theorem walkBound {l : Nat} {log : List Nat} {n : Nat} (h : Walk l log n) : n ≤ l := by
  induction h <;> omega
example : ¬ Walk 2 [3, 2, 1] 3 := fun h => absurd (walkBound h) (by decide)
example : ¬ Walk 2 [2] 2 := by intro h; cases h with | advance p _ => cases p | pause p => cases p
example : ¬ Walk 2 [1] 0 := by intro h; cases h

-- lessons: windows
theorem window2 (a b c : Nat) : Regular 2 [a, b, c] ↔ (0 ∈ [a, b] ∧ 0 ∈ [b, c]) := by
  constructor
  · intro h; exact ⟨h [] [a, b] [c] rfl rfl, h [a] [b, c] [] rfl rfl⟩
  · rintro ⟨h, k⟩ left part right e len
    match part, len with
    | [x, y], _ =>
      match left with
      | [] => simp at e; obtain ⟨rfl, rfl, _⟩ := e; exact h
      | [_] => simp at e; obtain ⟨_, rfl, rfl, _⟩ := e; exact k
      | _ :: _ :: l => cases l <;> simp at e
example : Regular 2 [0, 5, 0] ∧ ¬ Regular 2 [0, 5, 5] := by rw [window2, window2]; decide
example : Regular 4 [2, 2, 1] := by
  intro left part right e len
  have := congrArg List.length e; simp at this; omega
example : ¬ Regular 0 [7] := fun h => nomatch h [] [] [7] rfl rfl
example : Regular 1 [0, 0] := by
  intro left part right e len
  match part, len with
  | [x], _ =>
    have : x ∈ [0, 0] := e ▸ (by simp)
    simp at this; simp [this]
example : Walk 2 [1, 1, 1] 1 ∧ ¬ Regular 3 [1, 1, 1] :=
  ⟨.pause (.pause (.advance .start (by decide))), fun h => by simpa using h [] [1, 1, 1] [] rfl rfl⟩

-- lessons: split-event
example : ¬ AfterOne [1, 2] := fun h => nomatch h [1] 2 [] rfl rfl
example : ¬ AfterOne [2, 1, 2] := fun h => nomatch h [2, 1] 2 [] rfl rfl
example : AfterOne [1] := by
  intro newer x older e h; subst h
  have : 2 ∈ [1] := e ▸ (by simp)
  simp at this
example : AfterOne [2, 1] := by
  intro newer x older e h; subst h
  match newer with
  | [] => simp at e; simp [← e]
  | _ :: l => simp at e; have : 2 ∈ [1] := e.2 ▸ (by simp); simp at this

-- lessons: chained-option answer-contract partial-promise accepted conversions byte-value
example : lastFirst [] = none ∧ lastFirst [[], [4]] = some 4 := by decide
example (look : Lookup) (law : Accurate look [7]) : look 0 = .ok (some 7) ∧ look 1 = .ok none := by
  constructor
  · obtain ⟨a, h, f⟩ := law 0; cases a <;> simp_all
  · obtain ⟨a, h, f⟩ := law 1; cases a <;> simp_all
example : AlwaysOk (fun _ => .ok none) := fun _ => ⟨none, rfl⟩
example (P : Nat → Prop) (test : Nat → Except String Bool) (h : Decides test P) (n : Nat) :
    (test n = .ok true → P n) ∧ (test n = .ok false → ¬ P n) :=
  ⟨fun e => (h n true e).mp rfl, fun e p => nomatch (h n false e).mpr p⟩
example : (200#8).toNat = 200 ∧ (200#8).toInt = -56 ∧ (BitVec.ofNat 8 258).toNat = 2 ∧ (BitVec.ofNat 8 456).toNat = 200 := by decide
example (a b : UInt8) : (a + b).toNat ≤ 255 := by have := (a + b).toNat_lt; omega

-- lessons: outbox-rules answer-contract
example (t : Transport) : Outbox t [4] 1 [⟨msgKey 4, t.send 0 (msgKey 4)⟩] 1 := .attempt .start (by simp) (by decide)
example (t : Transport) : Outbox t [4] 2 [⟨msgKey 4, t.send 1 (msgKey 4)⟩, ⟨msgKey 4, t.send 0 (msgKey 4)⟩] 2 :=
  .attempt (.attempt .start (by simp) (by decide)) (by simp) (by decide)
example (shelf' : Lookup) (h : ∀ i, shelf' i = .ok none) : Accurate shelf' [] := fun i => ⟨none, h i, by simp⟩

-- lessons: pairs dot-calls transform count arithmetic checked-add reachability
example : (visit 0).2.1 = true ∧ (visit 4).2.2 = 5 ∧ dark.twice = 14 ∧ [3, 1].map bump = [4, 2] := by decide
example : colours [.gap, .dot 5, .edge, .dot 2] = [5, 2] ∧ bright [.gap, .dot 5, .dot 5, .edge, .dot 2] = 2 := by decide
example (k : Nat) : bright (List.replicate k .gap) = 0 := by
  have : colours (List.replicate k .gap) = [] := by simp [colours]
  simp [bright, this]
example (xs : List Nat) : xs.countP (· > 5) = (xs.filter (· > 5)).length := by simp [List.countP_eq_length_filter]
example : 2 + 1 - 5 + 4 = 4 ∧ pages 9 4 = 3 ∧ pages 10 4 = 3 ∧ pages 8 4 = 2 ∧ min 500 100 ≤ 100 := by decide
example (x y : U8) (h : x.val + y.val ≤ 255) :
    ∃ z, addChecked x y = .ok z ∧ z.val = x.val + y.val := ⟨⟨_, h⟩, by simp [addChecked, h], rfl⟩
example (x y : U8) (h : x.val + y.val = 300) : addChecked x y = .error "overflow" := by simp [addChecked, h]
example (n limit : UInt8) (h : n < limit) : (n + 1).toNat = n.toNat + 1 := by
  have small := UInt8.lt_iff_toNat_lt.mp h
  have top := limit.toNat_lt
  rw [UInt8.toNat_add]
  exact Nat.mod_eq_of_lt (by simp; omega)
theorem reachBounds {a b : Nat} (h : Reach 2 a b) : a ≤ b ∧ (a ≤ 2 → b ≤ 2) := by
  induction h with
  | refl => exact ⟨Nat.le_refl _, id⟩
  | tail _ last ih => unfold Step at last; omega
example : Reach 2 0 0 ∧ Reach 2 0 2 ∧ ¬ Reach 2 0 3 ∧ ¬ Reach 2 2 1 :=
  ⟨.refl, .tail (.tail .refl (.inl ⟨by decide, rfl⟩)) (.inl ⟨by decide, rfl⟩),
    fun h => absurd ((reachBounds h).2 (by decide)) (by decide), fun h => absurd (reachBounds h).1 (by decide)⟩

-- lessons: do-steps partial-promise
example : inspectAt shelf 0 = .ok true ∧ inspectAt shelf 1 = .ok false ∧ inspectAt shelf 2 = .error "offline" := ⟨rfl, rfl, rfl⟩
example : inspectAt (fun _ => .ok (some 0)) 5 = .ok false := rfl
example : WhenOk (fun _ => .error "off") (5 < ·) ∧ ¬ AlwaysOk (fun _ => .error "off") :=
  ⟨fun _ _ h => (nomatch h), fun h => (nomatch h 0)⟩
example : WhenOk (fun _ => .ok none) (5 < ·) ∧ AlwaysOk (fun _ => .ok none) :=
  ⟨fun _ _ h => (nomatch h), fun _ => ⟨none, rfl⟩⟩
example : WhenOk (fun _ => .ok (some 8)) (5 < ·) ∧ AlwaysOk (fun _ => .ok (some 8)) :=
  ⟨fun _ _ h => by simp at h; omega, fun _ => ⟨some 8, rfl⟩⟩
example : ¬ WhenOk (fun _ => .ok (some 3)) (5 < ·) ∧ AlwaysOk (fun _ => .ok (some 3)) :=
  ⟨fun h => absurd (h 0 3 rfl) (by decide), fun _ => ⟨some 3, rfl⟩⟩

-- lessons: time-direction split-event
example : Diary [0, 1, 2] 3 := .tick (.tick (.tick .start))
example : ∃ newer older, [2, 1, 2] = newer ++ 2 :: older ∧ 1 ∈ older := ⟨[], [1, 2], rfl, by decide⟩

-- lessons: conditional-witness binder-kinds
example : ¬ ∃ a b : Nat, a < 1 ∧ b < 1 ∧ a + b = 1 := by omega
example (f : Nat → Nat) : ¬ ∀ n, (fun k => k < 0) (f n) := fun h => absurd (h 0) (Nat.not_lt_zero _)

-- lessons: guide-inputs guide-device guide-limits audit-method
example (g : Guide) : g.book.entries ≠ [] := fun h => by simpa [h] using pickListed g true
example : ∃ g : Guide, g.pick false = g.pick true ∧ ¬ Complete g.book :=
  ⟨⟨⟨[2, 2], (· = 2), by simp⟩, fun _ => 2, fun _ => rfl⟩, rfl, fun h => absurd h.unique (by decide)⟩
example (c : Catalogue) : Faithful ⟨fun _ => False, fun _ => .error "off"⟩ c := ⟨fun _ h => h.elim⟩
example (c : Catalogue) (_ : c.entries = [2, 7]) :
    Faithful ⟨(· = 2), fun n => if n = 2 then .ok (some 2) else if n = 5 then .ok (some 9) else .error "off"⟩ c :=
  ⟨by intro n _ s; simp at s; simp [s]⟩
example : ∀ b, Visible screen smallGuide.book (smallGuide.pick b) := fun b =>
  ⟨smallGuide.pick b, pickListed smallGuide b, rfl, rfl⟩
example (look : Lookup) (law : Accurate look []) (i : Nat) : look i = .ok none := by
  obtain ⟨answer, ok, fits⟩ := law i
  cases answer <;> simp_all
example : ∃ look, Accurate look [3, 3] ∧ look 0 = look 1 :=
  ⟨fun i => .ok [3, 3][i]?, fun i => ⟨[3, 3][i]?, rfl, by
    cases h : [3, 3][i]? with
    | none => exact List.getElem?_eq_none_iff.mp h
    | some n => rfl⟩, rfl⟩

-- lessons: outbox-parts outbox-rules outbox-audit outbox-cases
example : Honest ⟨fun _ => False, fun _ => False, fun _ _ => .ok true⟩ := ⟨fun h _ => h.elim⟩
example : Outbox notebook [4] 2 [] 0 := .start
example (t : Transport) (queue : List Nat) (limit n : UInt8) (a b c : Attempt) (rest : List Attempt)
    (h : Outbox t queue limit (a :: b :: c :: rest) n) : 2 < limit.toNat :=
  Nat.lt_of_lt_of_le (by simp) (outboxAudit h).1
example (t : Transport) (limit n : UInt8) (a : Attempt) (rest : List Attempt)
    (h : Outbox t [4] limit (a :: rest) n) : a.key = msgKey 4 := by
  obtain ⟨m, hm, e⟩ := (outboxAudit h).2.1 a (by simp)
  simp at hm; exact hm ▸ e
example (t : Transport) (queue : List Nat) (limit n : UInt8) (log : List Attempt)
    (h : Outbox t queue limit log n) : log.length ≤ 255 := by
  have := (outboxAudit h).1; have := limit.toNat_lt; omega
example : ∃ log n, Outbox notebook [4, 5] 2 log n ∧ log.length = 2 ∧ ∀ a ∈ log, a.key = msgKey 4 :=
  ⟨_, _, .attempt (.attempt .start (m := 4) (by simp) (by decide)) (m := 4) (by simp) (by decide), rfl, by simp⟩
example : notebook.send 0 100 = .ok false ∧ notebook.send 0 3 = .ok true := ⟨rfl, rfl⟩
def keeper : Transport := ⟨fun _ => True, fun _ => True, fun _ _ => .ok true⟩
example : Honest keeper ∧ ∃ a, Outbox keeper [4] 1 [a] 1 ∧ a.key = msgKey 4 ∧ a.answer = .ok true ∧ keeper.stored a.key :=
  ⟨⟨fun _ _ => trivial⟩, _, .attempt .start (m := 4) (by simp) (by decide), rfl, rfl, trivial⟩
example : ∃ a, Outbox silentLine [4] 1 [a] 1 ∧ a.answer = .error "offline" ∧ ∀ k, ¬ silentLine.stored k :=
  ⟨_, .attempt .start (m := 4) (by simp) (by decide), rfl, fun _ h => h⟩
example (g : Guide) (apart : g.pick false ≠ g.pick true) :
    let f := fun b => g.pick !b
    (∀ b, f b ∈ g.book.entries) ∧ f false ≠ f true ∧
      ∀ d : Device, Faithful d g.book → (∀ b, d.serves (f b)) → ∀ b, Visible d g.book (f b) :=
  ⟨fun b => pickListed g !b, fun h => apart h.symm, fun _ law serves b =>
    ⟨g.pick !b, pickListed g !b, law.copies (pickListed g !b) (serves b), rfl⟩⟩
