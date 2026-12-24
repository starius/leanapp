import Lean

/-- Retrieving the final registration agrees with the upstream overwrite fold,
including the fallback when there are no registrations in any module.
The extension uses this identity with `wrap := pure` in Lean's import monad. -/
theorem verbose_import_latest_eq {α β : Type} (fallback : α) (wrap : α → β)
    (entries : Array (Array α)) :
    wrap ((entries.findSomeRev? Array.back?).getD fallback) =
      Lean.mkStateFromImportedEntries (fun _ entry => wrap entry) (wrap fallback) entries := by
  generalize h : entries.size = n
  induction n generalizing entries with
  | zero =>
    rw [Array.eq_empty_of_size_eq_zero h]
    rfl
  | succ n ih =>
    obtain ⟨earlier, items, rfl⟩ := Array.exists_push_of_size_eq_add_one h
    have prev := ih earlier (by simpa using h)
    unfold Lean.mkStateFromImportedEntries at prev ⊢
    rw [Array.foldl_push]
    by_cases empty : items = #[]
    · subst items
      rw [Array.findSomeRev?_push_of_isNone (by simp)]
      exact prev
    · obtain ⟨prior, last, rfl⟩ := Array.exists_push_of_ne_empty empty
      rw [Array.findSomeRev?_push_of_isSome (by simp), Array.foldl_push]
      simp

/-- Specialization to the two definitions of the Verbose import callback. -/
theorem verbose_single_value_import_eq {α : Type} [Inhabited α]
    (entries : Array (Array α)) :
    (pure ((entries.findSomeRev? Array.back?).getD default) : Lean.ImportM α) =
      Lean.mkStateFromImportedEntries (fun _ entry => pure entry) (pure default) entries :=
  verbose_import_latest_eq default (pure : α → Lean.ImportM α) entries
