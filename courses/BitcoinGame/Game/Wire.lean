import Game.Protocol.BtcLean.Serialize.CompactSize

/-! The byte layer. Arbitrary byte lists are deliberately distinct from checked transactions. -/
namespace Bitcoin

abbrev Bytes := List UInt8
abbrev little := BtcLean.Serialize.encodeBitVecLE
abbrev readLE := BtcLean.Serialize.decodeBitVecLE
abbrev compact := BtcLean.CompactSize.encode
abbrev readCount := BtcLean.CompactSize.decode

theorem little_size (n : Nat) (v : BitVec (8 * n)) : (little n v).length = n :=
  BtcLean.Serialize.encodeBitVecLE_length n v

theorem read_little (n : Nat) (v : BitVec (8 * n)) (tail : Bytes) :
    readLE n (little n v ++ tail) = some (v, tail) :=
  BtcLean.Serialize.decodeBitVecLE_encodeBitVecLE n v tail

theorem read_compact (n : UInt64) (tail : Bytes) :
    readCount (compact n ++ tail) = some (n, tail) :=
  BtcLean.CompactSize.decode_encode n tail

theorem canonical (bs : Bytes) (n : UInt64) (tail : Bytes) :
    readCount bs = some (n, tail) → bs = compact n ++ tail :=
  BtcLean.CompactSize.decode_canonical bs n tail

/-- Parse precisely one count. No other fields may follow. -/
def wholeCount (bs : Bytes) : Option UInt64 :=
  match readCount bs with
  | some (n, []) => some n
  | _ => none

end Bitcoin
