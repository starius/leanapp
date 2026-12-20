import Game.Transactions
import Game.Protocol.BtcLean.Script.Interpreter.Eval

/-! One-script evaluation and explicit interfaces for the surrounding spend checks.
The basic demonstrations have no signatures or lock-time instructions. -/
namespace Bitcoin
open BtcLean.Script

abbrev Instruction := Token
abbrev readToken := Token.read
abbrev truth := castToBool
abbrev scriptInt := ScriptNum.decode

theorem fewer {op : UInt8} {bs rest : Bytes} {token : Instruction}
    (h : readToken op bs = some (token, rest)) : rest.length < (op :: bs).length :=
  Token.read_progress h

abbrev Stack := List Bytes

/-- A comparable representation of the original evaluator's result. -/
inductive Outcome where
  | ok (stack : Stack)
  | error (reason : ScriptError)
  deriving DecidableEq

def execute (code : Bytes) (stack : Stack) : Outcome :=
  match eval .all .base .rejectAll 0 code stack with
  | .ok s => .ok s
  | .error e => .error e

/-- For the signature-free IF fixture only, after spend-mode checks. Its budget
is never consumed. This is not the Taproot spend-mode dispatcher. -/
def tapIf (item : Bytes) : Outcome :=
  match eval .all .tapscript .rejectAll 50 [0x63, 0x52, 0x67, 0x53, 0x68] [item] with
  | .ok s => .ok s
  | .error e => .error e

def topTrue : Outcome → Bool
  | .ok (item :: _) => truth item
  | _ => false

/-- The ordinary legacy case with no P2SH or witness program. Each script has
its own control state and altstack. Only the main stack passes between runs. -/
def legacyPair (unlock lock : Bytes) : Bool :=
  match execute unlock [] with
  | .error _ => false
  | .ok args => topTrue (execute lock args)

/-- Necessary gates for active P2SH. The caller checks the redeem-script hash
and carries out the inner spend, including any nested witness checks. -/
def scriptHashGates (pushOnly hashMatches innerAccepted : Bool) : Bool :=
  pushOnly && hashMatches && innerAccepted

inductive Route where
  | keyHash | scriptHash | taproot | invalidV0 | future
  deriving DecidableEq

/-- Dispatch *after* recognizing a witness program with version 0..16 and
length 2..40, with BIP141 active. A return value is a route, never approval. -/
def route (taprootActive nested : Bool) (version size : Nat) : Route :=
  if version = 0 then
    if size = 20 then .keyHash else if size = 32 then .scriptHash else .invalidV0
  else if taprootActive && !nested && version == 1 && size == 32 then .taproot
  else .future

inductive TapPath where
  | missing | key | script
  deriving DecidableEq

/-- The caller has already identified and removed any BIP341 annex. -/
def tapPath (remaining : List Bytes) : TapPath :=
  match remaining with
  | [] => .missing
  | [_] => .key
  | _ => .script

/-- BIP66 checks the signature envelope, independently of ECDSA validity. -/
abbrev strictEncoding := isValidSignatureEncoding

/-- The selected P2PKH template, assuming the required two pushes and successful
encoding checks. HASH160, the prescribed message digest and ECDSA verification
are parameters supplied by the caller. -/
structure Auth where
  keyHash : Bytes → BitVec 160
  verify : Digest → Bytes → Bytes → Bool

def keySpend (auth : Auth) (expected : BitVec 160) (msg : Digest) (sig key : Bytes) : Bool :=
  decide (auth.keyHash key = expected) && auth.verify msg sig key

/-- BIP143 SIGHASH_ALL without ANYONECANPAY. The caller derives each aggregate
double hash and the correct scriptCode, including any code-separator processing.
Digest words represent their raw wire bytes in little-endian order. -/
structure V0Context where
  version : UInt32
  prevoutsHash : Digest
  sequencesHash : Digest
  prev : Outpoint
  scriptCode : Bytes
  amount : UInt64
  sequence : UInt32
  outputsHash : Digest
  lockTime : UInt32

def witnessMessage (c : V0Context) : Bytes :=
  little 4 c.version.toBitVec ++ little 32 c.prevoutsHash ++ little 32 c.sequencesHash ++
  outpointBytes c.prev ++ field c.scriptCode ++ little 8 c.amount.toBitVec ++
  little 4 c.sequence.toBitVec ++ little 32 c.outputsHash ++ little 4 c.lockTime.toBitVec ++
  [1, 0, 0, 0]

/-- A layout fixture. Digest values are stand-ins, not a signed transaction. -/
def v0Example (value : UInt64) : V0Context :=
  ⟨2, 1, 2, old, [0x51], value, 0xffffffff, 3, 0⟩

/-- Selected BIP341 key-path preimage for SIGHASH_DEFAULT without annex.
The five aggregate SHA-256 digests come from the full transaction and spent outputs.
The initial zero is the epoch, the next zero the hash type. The tagged hash is external. -/
structure TapContext where
  version : UInt32
  lockTime : UInt32
  prevoutsHash : Digest
  amountsHash : Digest
  scriptsHash : Digest
  sequencesHash : Digest
  outputsHash : Digest
  inputIndex : UInt32

def tapMessage (c : TapContext) : Bytes :=
  [0, 0] ++ little 4 c.version.toBitVec ++ little 4 c.lockTime.toBitVec ++
  little 32 c.prevoutsHash ++ little 32 c.amountsHash ++ little 32 c.scriptsHash ++
  little 32 c.sequencesHash ++ little 32 c.outputsHash ++
  [0] ++ little 4 c.inputIndex.toBitVec

end Bitcoin
