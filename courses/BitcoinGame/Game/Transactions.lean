import Game.Wire

/-! Wire encodings and selected transaction rules. The transaction type models
the decoded fields, including shapes that would fail validation. All list
counts in the teaching examples fit UInt64. Hashes are supplied functions. -/
namespace Bitcoin

abbrev Digest := BitVec 256
abbrev Hash256 := Bytes → Digest

structure Outpoint where
  id : Digest
  index : UInt32
  deriving DecidableEq

structure Input where
  prev : Outpoint
  scriptSig : Bytes
  sequence : UInt32
  witness : List Bytes := []

structure Output where
  value : UInt64
  scriptPubKey : Bytes

structure Tx where
  version : UInt32
  inputs : List Input
  outputs : List Output
  lockTime : UInt32

def maxMoney : Nat := 21000000 * 100000000

def prevouts (tx : Tx) : List Outpoint := tx.inputs.map Input.prev

def outputTotal (tx : Tx) : Nat := (tx.outputs.map fun o => o.value.toNat).sum

/-- A necessary subset of the stateless checks. Coinbase and size rules are separate. -/
def basicChecks (tx : Tx) : Bool :=
  !tx.inputs.isEmpty && !tx.outputs.isEmpty &&
  decide (prevouts tx).Nodup && decide (outputTotal tx ≤ maxMoney)

/-- An invented outpoint, unrelated to the on-chain examples. -/
def old : Outpoint := ⟨42, 0⟩
def fresh : Outpoint := ⟨107, 0⟩
def sourceInput : Input := ⟨old, [0x52, 0x53], 0xffffffff, []⟩
def payment : Tx := ⟨2, [sourceInput], [⟨4700, [0x51]⟩], 0⟩
def emptyTx : Tx := ⟨1, [], [], 0⟩
def doubled : Tx := { payment with inputs := [sourceInput, sourceInput] }

def count (xs : List α) : Bytes := compact (UInt64.ofNat xs.length)
def field (xs : Bytes) : Bytes := count xs ++ xs
def outpointBytes (p : Outpoint) : Bytes := little 32 p.id ++ little 4 p.index.toBitVec
def inputBytes (i : Input) : Bytes :=
  outpointBytes i.prev ++ field i.scriptSig ++ little 4 i.sequence.toBitVec
def outputBytes (o : Output) : Bytes := little 8 o.value.toBitVec ++ field o.scriptPubKey
def witnessBytes (stack : List Bytes) : Bytes := count stack ++ stack.flatMap field
def bodyBytes (tx : Tx) : Bytes :=
  count tx.inputs ++ tx.inputs.flatMap inputBytes ++ count tx.outputs ++ tx.outputs.flatMap outputBytes
def stripped (tx : Tx) : Bytes :=
  little 4 tx.version.toBitVec ++ bodyBytes tx ++ little 4 tx.lockTime.toBitVec

/-- BIP144 serialization uses the extended form only if some witness stack is nonempty. -/
def wire (tx : Tx) : Bytes :=
  if tx.inputs.any (fun i => !i.witness.isEmpty) then
    little 4 tx.version.toBitVec ++ [0, 1] ++ bodyBytes tx ++
      tx.inputs.flatMap (fun i => witnessBytes i.witness) ++ little 4 tx.lockTime.toBitVec
  else stripped tx

def txid (hash : Hash256) (tx : Tx) := hash (stripped tx)
def wtxid (hash : Hash256) (tx : Tx) := hash (wire tx)

/-- A one-input transaction skeleton for studying serialization alone. -/
def withStack (items : List Bytes) : Tx := { payment with
  inputs := [{ sourceInput with witness := items }] }

structure Coin where
  value : Nat
  birth : Nat
  coinbase : Bool
  lockedBy : Bytes
  deriving DecidableEq

abbrev View := Outpoint → Option Coin

def mature (coin : Coin) (height : Nat) : Bool :=
  !coin.coinbase || decide (coin.birth + 100 ≤ height)

def fee (available sent : Nat) : Nat := available - sent

/-- One ordinary input, one output. The caller supplies the authorization verdict,
fresh outpoint and output. The exercise assumes other structural and time checks. -/
def move (view : View) (height : Nat) (src dst : Outpoint) (out : Output)
    (authorized : Bool) : Option View := do
  let coin ← view src
  guard (view dst = none ∧ src ≠ dst)
  guard (authorized && mature coin height)
  guard (out.value.toNat ≤ coin.value ∧ coin.value ≤ maxMoney)
  let replacement : Coin := ⟨out.value.toNat, height, false, out.scriptPubKey⟩
  return fun p => if p = src then none else if p = dst then some replacement else view p

def original : Coin := ⟨5000, 100, true, [0x93, 0x55, 0x87]⟩
def before : View := fun p => if p = old then some original else none
def paying : Output := ⟨4700, [0x51]⟩
def after : Option View := move before 200 old fresh paying true

end Bitcoin
