import Game.Script

/-! Mainnet time rules and selected block predicates. A chain context supplies
ancestor times, spent coins and rule activation. All ages are checked at the
height of the candidate block. -/
namespace Bitcoin

/-- For an absolute time lock, use candidate time before BIP113 and the
parent's median time past after activation. A final sequence on every input
disables the transaction-level lock. -/
def finalAt (height clock : Nat) (lock : UInt32) (sequences : List UInt32) : Bool :=
  lock == 0 || decide (lock.toNat < if lock.toNat < 500000000 then height else clock) ||
    sequences.all (· == 0xffffffff)

/-- A single BIP68 input. The caller supplies MTP of the block before the
coin was mined and MTP of the candidate's parent, respectively. -/
def oldEnough (active : Bool) (version sequence : UInt32)
    (birth priorMTP height parentMTP : Nat) : Bool :=
  let units := (sequence &&& 0xffff).toNat
  if !active || version < 2 || sequence &&& 0x80000000 != 0 then true
  else if sequence &&& 0x00400000 == 0 then decide (birth + units ≤ height)
  else decide (priorMTP + 512 * units ≤ parentMTP)

/-- The CLTV comparison after parsing a nonnegative Script number. -/
def checkLock (required : Nat) (lock sequence : UInt32) : Bool :=
  (decide (required < 500000000) == decide (lock.toNat < 500000000)) &&
    decide (required ≤ lock.toNat) && sequence != 0xffffffff

/-- CSV for a parsed nonnegative operand. Only the disable, type and mask
bits matter, so this representation uses the low 32 bits of that operand. -/
def checkSequence (required version sequence : UInt32) : Bool :=
  required &&& 0x80000000 != 0 ||
    (decide (2 ≤ version) && sequence &&& 0x80000000 == 0 &&
      (required &&& 0x00400000) == (sequence &&& 0x00400000) &&
      decide ((required &&& 0xffff) ≤ (sequence &&& 0xffff)))

def isCoinbase (tx : Tx) : Bool :=
  match tx.inputs with
  | [i] => decide (i.prev = ⟨0, 0xffffffff⟩)
  | _ => false

def positioned : List Tx → Bool
  | [] => false
  | first :: others => isCoinbase first && others.all (fun tx => !isCoinbase tx)

/-- The BIP34 prefix uses Script's minimal integer push, including the
special single-byte forms for heights 1 through 16. -/
def heightPrefix (height : Nat) : Bytes :=
  if height = 0 then [0]
  else if height ≤ 16 then [UInt8.ofNat (80 + height)]
  else BtcLean.Script.pushEncoding (BtcLean.Script.ScriptNum.encode height)

def rewardTx : Tx :=
  ⟨1, [⟨⟨0, 0xffffffff⟩, [3, 0x5b, 0x7a, 3], 0xffffffff, []⟩],
     [⟨0, [0x51]⟩], 0⟩

structure Header where
  version : UInt32
  parent : Digest
  merkle : Digest
  time : UInt32
  bits : UInt32
  nonce : UInt32

def headerBytes (h : Header) : Bytes :=
  little 4 h.version.toBitVec ++ little 32 h.parent ++ little 32 h.merkle ++
  little 4 h.time.toBitVec ++ little 4 h.bits.toBitVec ++ little 4 h.nonce.toBitVec

def blockBytes (h : Header) (txs : List Tx) : Bytes :=
  headerBytes h ++ count txs ++ txs.flatMap wire

/-- An explicit three-leaf example of the odd-node duplication rule. The
caller supplies double SHA-256 over the pair of serialized digests. -/
def rootOfThree (pair : Digest → Digest → Digest) (a b c : Digest) : Digest :=
  pair (pair a b) (pair c c)

/-- The supplied root uses a zero coinbase leaf. The caller has found the
last matching commitment output and compared it with the hash of the root
and reserved value. This gate checks the conditional witness requirement. -/
def witnessGate (active hasWitness : Bool) (commitmentMatches : Option Bool)
    (reserved : Stack) : Bool :=
  match active, commitmentMatches with
  | true, some matchesHash =>
    match reserved with
    | [item] => item.length == 32 && matchesHash
    | _ => false
  | _, _ => !hasWitness

/-- The scheduled mainnet subsidy, independent of the fees actually collected. -/
def subsidy (height : Nat) : Nat :=
  let halvings := height / 210000
  if 64 ≤ halvings then 0 else 5000000000 >>> halvings

def weight (base total : Nat) : Nat := 3 * base + total

def sigCost (legacy p2sh witness : Nat) : Nat := 4 * (legacy + p2sh) + witness

structure Spend where
  src : Outpoint
  dst : Outpoint
  output : Output
  authorized : Bool

def firstSpend : Spend := ⟨old, fresh, paying, legacyPair sourceInput.scriptSig original.lockedBy⟩
def secondSpend : Spend := ⟨fresh, ⟨108, 0⟩, ⟨4600, [0x51]⟩, true⟩

/-- Model the ordered non-coinbase part of a block for one-input, one-output
transactions with fresh spendable outputs. No fees or partial updates are
returned on failure. The input view is a function, so it remains available. -/
def connect (height : Nat) (view : View) : List Spend → Option (View × Nat)
  | [] => some (view, 0)
  | s :: rest => do
    let coin ← view s.src
    let next ← move view height s.src s.dst s.output s.authorized
    let (last, otherFees) ← connect height next rest
    let fees := fee coin.value s.output.value.toNat + otherFees
    guard (fees ≤ maxMoney)
    return (last, fees)

def feesOf (spends : List Spend) : Option Nat :=
  (connect 200 before spends).map Prod.snd

end Bitcoin
