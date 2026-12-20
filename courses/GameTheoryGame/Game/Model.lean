import Game.Economics.NashEquilibrium
import Mathlib.Algebra.Order.Field.Rat
import Mathlib.Basic.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Ring

/-! Small strategic models for the course. The Boolean games have named player roles,
and each displayed payoff pair lists the row player's utility first. -/
namespace GT

abbrev Table := Bool → Bool → ℕ × ℕ

def dilemma : Table
  | false, false => (3, 3)
  | false, true  => (0, 5)
  | true, false  => (5, 0)
  | true, true   => (1, 1)

def profile (r c : Bool) : Bool → Bool := fun i => if i then c else r

def strategic (u : Table) : StrategicGame Bool ℕ where
  strategy := fun _ => Bool
  payoff s i := if i then (u (s false) (s true)).2 else (u (s false) (s true)).1

def replaceRow (r c a : Bool) : Bool → Bool :=
  StrategicGame.deviate (G := strategic dilemma) (profile r c) false a

def rowBest (u : Table) (r c : Bool) : Prop :=
  ∀ a, (u a c).1 ≤ (u r c).1

def colBest (u : Table) (r c : Bool) : Prop :=
  ∀ b, (u r b).2 ≤ (u r c).2

def pureNash (u : Table) (r c : Bool) : Prop := rowBest u r c ∧ colBest u r c

/-- The pair notation checks exactly the strategic game's unilateral deviations. -/
theorem strategic_iff (u : Table) (r c : Bool) :
    IsNashEquilibrium (strategic u) (profile r c) ↔ pureNash u r c := by
  constructor
  · intro h
    exact ⟨fun a => h false a, fun b => h true b⟩
  · intro h i
    cases i
    · exact h.1
    · exact h.2

def assurance : Table
  | false, false => (4, 4)
  | false, true  => (0, 2)
  | true, false  => (2, 0)
  | true, true   => (2, 2)

def venues : Table
  | false, false => (3, 2)
  | true, true   => (2, 3)
  | _, _         => (0, 0)

def weakChoice (invest demand : Bool) : ℕ :=
  if invest && demand then 3 else 1

def eliminate : Table
  | false, false => (3, 2)
  | false, true  => (2, 0)
  | true, false  => (1, 0)
  | true, true   => (0, 2)

def prob (p : ℚ) : Prop := 0 ≤ p ∧ p ≤ 1

def lottery (p x y : ℚ) : ℚ := p * x + (1 - p) * y

def pennies (p q : ℚ) : ℚ := lottery p (lottery q 1 (-1)) (lottery q (-1) 1)

def fairSaddle (p q v : ℚ) : Prop :=
  prob p ∧ prob q ∧ (∀ b, prob b → v ≤ pennies p b) ∧ (∀ a, prob a → pennies a q ≤ v)

inductive Hand | rock | paper | scissors

def handScore : Hand → Hand → ℤ
  | .rock, .scissors | .scissors, .paper | .paper, .rock => 1
  | .scissors, .rock | .paper, .scissors | .rock, .paper => -1
  | _, _ => 0

def entry : Table
  | false, _     => (1, 3)
  | true, false  => (2, 2)
  | true, true   => (0, 0)

def entrySPE (enter fight : Bool) : Prop :=
  pureNash entry enter fight ∧ colBest entry true fight

def splitPie (offer accept : Bool) : ℕ × ℕ :=
  if accept then (if offer then (3, 3) else (4, 2)) else (1, 1)

def bargaining (offer : Bool) (plan : Bool → Bool) : Prop :=
  (∀ o a, (splitPie o a).2 ≤ (splitPie o (plan o)).2) ∧
  (∀ o, (splitPie o (plan o)).1 ≤ (splitPie offer (plan offer)).1)

def blind (plan : Bool → Bool) : Prop := plan false = plan true

def stageScore (a b : Bool) : ℕ := (dilemma a b).1

def grimOK (d : ℚ) : Prop := 5 * (1 - d) + d * 1 ≤ 3

def typePay (high buy good : Bool) : ℤ :=
  if buy then (if good then (if high then 5 else 1) else -2) else 0

def interim (high buy : Bool) : ℤ := typePay high buy true + typePay high buy false

def informedBest (plan : Bool → Bool) : Prop :=
  ∀ t a, interim t a ≤ interim t (plan t)

def sellerProfit (premium : Bool) (plan : Bool → Bool) : ℕ :=
  (if plan false then (if premium then 2 else 1) else 0) +
  (if plan true then (if premium then 2 else 1) else 0)

def buyerValue (premium high buy : Bool) : ℤ :=
  interim high buy + (if buy && !premium then 2 else 0)

def bayesNash (plan : Bool → Bool) (premium : Bool) : Prop :=
  (∀ t a, buyerValue premium t a ≤ buyerValue premium t (plan t)) ∧
  (∀ p, sellerProfit p plan ≤ sellerProfit premium plan)

def signalPay (high degree hired : Bool) : ℤ :=
  (if hired then 3 else 0) - (if degree then (if high then 1 else 4) else 0)

def hiringPay (high hire : Bool) : ℤ :=
  if hire then (if high then 2 else -1) else 0

def senderIC (send hire : Bool → Bool) : Prop :=
  ∀ t m, signalPay t m (hire m) ≤ signalPay t (send t) (hire (send t))

def receiverIC (belief hire : Bool → Bool) : Prop :=
  ∀ m a, hiringPay (belief m) a ≤ hiringPay (belief m) (hire m)

def bidGain (v bid rival : ℤ) : ℤ := if rival ≤ bid then v - rival else 0

def device (r c : Bool) : ℚ := if r = c then 1/2 else 0

def meetPay (r c : Bool) : ℚ := if r = c then 1 else 0

def obey (law : Bool → Bool → ℚ) : Prop :=
  ∀ r a, law r false * meetPay a false + law r true * meetPay a true ≤
         law r false * meetPay r false + law r true * meetPay r true

def corePair (x y : ℚ) : Prop := x + y = 10 ∧ 2 ≤ x ∧ 4 ≤ y

-- Each of the two possible bijections on Bool is its own inverse.
def blocking (pair : Bool → Bool) (w f : Bool) : Prop :=
  (if w = f then (2 : ℕ) else 1) > (if w = pair w then 2 else 1) ∧
  (if w = f then (2 : ℕ) else 1) > (if pair f = f then 2 else 1)

def cost (a b : Bool) : ℕ := if a = b then 2 else 1

def congestion (a b : Bool) : ℕ := if a = b then 3 else 2

def blend (p x y : ℝ) : ℝ := p * x + (1 - p) * y

def gain (p x y : ℝ) : ℝ := max (x - blend p x y) 0

noncomputable def adjust (p x y : ℝ) : ℝ :=
  (p + gain p x y) / (1 + gain p x y + gain (1 - p) y x)

/-- An algebraic fixed-point test for a player with two actions. -/
theorem fixedBest (p x y : ℝ) (hp : 0 ≤ p ∧ p ≤ 1) (h : adjust p x y = p) :
    x ≤ blend p x y ∧ y ≤ blend p x y := by
  have u := hp.1
  have v := hp.2
  unfold adjust gain at h
  have hs : blend (1 - p) y x = blend p x y := by unfold blend; ring
  rw [hs] at h
  have hn : 1 + max (x - blend p x y) 0 + max (y - blend p x y) 0 > 0 := by
    linarith [le_max_right (x - blend p x y) (0 : ℝ), le_max_right (y - blend p x y) (0 : ℝ)]
  rw [div_eq_iff hn.ne'] at h
  have zero : p * (x - blend p x y) + (1 - p) * (y - blend p x y) = 0 := by
    unfold blend
    ring
  constructor
  · by_contra! hx
    have hy : y ≤ blend p x y := by
      by_contra! hy
      rcases lt_or_eq_of_le u with hpos | hz
      · nlinarith [mul_pos hpos (sub_pos.mpr hx), mul_nonneg (sub_nonneg.mpr v) (sub_pos.mpr hy).le]
      · rw [← hz] at hy
        simp [blend] at hy
    rw [max_eq_left (by linarith : 0 ≤ x - blend p x y),
      max_eq_right (by linarith : y - blend p x y ≤ 0)] at h
    have pa : p = 1 := by
      by_contra hne
      nlinarith [mul_pos (sub_pos.mpr (lt_of_le_of_ne v hne)) (sub_pos.mpr hx)]
    rw [pa] at hx
    simp [blend] at hx
  · by_contra! hy
    have hx : x ≤ blend p x y := by
      by_contra! hx
      rcases lt_or_eq_of_le u with hpos | hz
      · nlinarith [mul_pos hpos (sub_pos.mpr hx), mul_nonneg (sub_nonneg.mpr v) (sub_pos.mpr hy).le]
      · rw [← hz] at hy
        simp [blend] at hy
    rw [max_eq_left (by linarith : 0 ≤ y - blend p x y),
      max_eq_right (by linarith : x - blend p x y ≤ 0)] at h
    have pb : p = 0 := by
      by_contra hne
      nlinarith [mul_pos (lt_of_le_of_ne u (Ne.symm hne)) (sub_pos.mpr hy)]
    rw [pb] at hy
    simp [blend] at hy

end GT
