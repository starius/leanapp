import Game.Metadata

/-! Win/loss games for the optional bridge to descriptive set theory. -/
namespace GT

def firstCan (win : Bool → Bool → Bool) : Prop :=
  ∃ a, ∀ b, win a b = true

def secondCan (win : Bool → Bool → Bool) : Prop :=
  ∃ plan : Bool → Bool, ∀ a, win a (plan a) = false

abbrev Run := ℕ → ℕ

def history (x : Run) (n : ℕ) : List ℕ :=
  List.ofFn fun i : Fin n => x i

def follows (second : Bool) (plan : List ℕ → ℕ) (x : Run) : Prop :=
  ∀ n, x (2*n + second.toNat) = plan (history x (2*n + second.toNat))

def openPayoff (win : Run → Prop) : Prop :=
  ∀ x, win x → ∃ n : ℕ, ∀ y : Run, (∀ k, k < n → y k = x k) → win y

end GT
