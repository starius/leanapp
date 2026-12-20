import Game.Blocks

/-! Selected mainnet checks. Hash values are given, never searched for.
Clock input, historical deployment and retrospective validation are distinct. -/
namespace Bitcoin

def powLimit : Nat := 2^224 - 1

/-- Decode the magnitude in arbitrary precision, then check the sign and mainnet
limit. Out-of-range magnitudes cannot be accepted through truncation. -/
def target (bits : UInt32) : Option Nat :=
  let size := bits.toNat / 2^24
  let mantissa := bits.toNat % 2^23
  let amount := if size ≤ 3 then mantissa >>> (8 * (3 - size))
    else mantissa <<< (8 * (size - 3))
  if (bits &&& 0x00800000) != 0 || amount == 0 || powLimit < amount then none
  else some amount

/-- A supplied hash is interpreted as a little-endian integer. Equality with
the target passes. The expected nBits field is a separate contextual check. -/
def meetsTarget (bits : UInt32) (digest : Digest) : Bool :=
  match target bits with
  | none => false
  | some n => decide (digest.toNat ≤ n)

/-- Raw mainnet target at a retarget boundary, before the compact encoding
rounds down. Caller supplies the valid prior target and the signed difference
between the final and first timestamps of the preceding 2016-block interval. -/
def retarget (previous : Nat) (elapsed : Int) : Nat :=
  let bounded := max 302400 (min elapsed 4838400)
  min powLimit (previous * bounded.toNat / 1209600)

def blockWork (validTarget : Nat) : Nat := 2^256 / (validTarget + 1)

def timeOK (median nodeClock stamp : Nat) : Bool :=
  decide (median < stamp ∧ stamp ≤ nodeClock + 7200)

def extendsTip (parentID : Digest) (expectedBits : UInt32) (h : Header) : Bool :=
  decide (h.parent = parentID) && h.bits == expectedBits

/-- A candidate has already undergone block validation. Work is cumulative.
An equal-work local tie break is deliberately left open. -/
structure Candidate where
  height : Nat
  work : Nat
  valid : Bool

def preferred (a b : Candidate) : Prop :=
  a.valid = true ∧ (b.valid = true → b.work ≤ a.work)

def genesisCoins : View := fun _ => none

/-- Core v28.0 historical block identities as 256-bit integers in display hex. -/
def repeatA : Digest := 0x00000000000a4d0a398161ffc163c503763b1f4360639393e0e4c8e300e0caec
def repeatB : Digest := 0x00000000000743f190a18c5577a3c2d2a1f610ae9601ac046a38084ccb7cd721
def p2shException : Digest := 0x00000000000002dc756eebf4f49723ed8d30cc28a5f108eb94b1ba88ac4f9c22
def tapException : Digest := 0x0000000000000000000f14c35b2d841e986ab5441de8c585d5ffe55ea1e395ad

/-- Explicit BIP30 overwrite-check schedule. The last argument says the parent
chain contains the pinned mainnet BIP34 block at the required height. -/
def enforce30 (height : Nat) (id : Digest) (hasBip34Ancestor : Bool) : Bool :=
  !(height == 91842 && id == repeatA || height == 91880 && id == repeatB) &&
  !(227931 < height && hasBip34Ancestor && height < 1983702)

/-- Flags in Core v28.0 GetBlockScriptFlags. The exception map is keyed by
the block hash. Deployment history and separate witness rules use other checks. -/
def replayFlags (height : Nat) (id : Digest) : BtcLean.Script.Flags where
  p2sh := id != p2shException
  witness := id != p2shException
  taproot := id != p2shException && id != tapException
  derSig := decide (363725 ≤ height)
  checkLockTimeVerify := decide (388381 ≤ height)
  checkSequenceVerify := decide (419328 ≤ height)
  nullDummy := decide (481824 ≤ height)

def deploymentHeight (height : Nat) : Bool := decide (709632 ≤ height)

/-- A BIP113 example of selecting the time source by the admitting height. -/
def clockAt (height blockTime parentMedian : Nat) : Nat :=
  if 419328 ≤ height then parentMedian else blockTime

/-- Mathematical specification given already measured size, cost and monetary
data. It covers only these four block limits, with consensus inputs in Nat. -/
structure Budget where
  base : Nat
  total : Nat
  cost : Nat
  fees : Nat
  claim : Nat
  height : Nat

def Within (b : Budget) : Prop :=
  weight b.base b.total ≤ 4000000 ∧ b.cost ≤ 80000 ∧
  b.fees ≤ maxMoney ∧ b.claim ≤ subsidy b.height + b.fees

/-- Same four inequalities written as early-exit checks. -/
def checkBudget (b : Budget) : Bool :=
  if 4000000 < weight b.base b.total then false
  else if 80000 < b.cost then false
  else if maxMoney < b.fees then false
  else decide (b.claim ≤ subsidy b.height + b.fees)

def edge : Budget := ⟨900000, 1300000, 80000, 400, 312500400, 840000⟩

end Bitcoin
