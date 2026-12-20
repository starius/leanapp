-- Adapted for Lean Offline from Roasbeef/btclean (Apache-2.0). See UPSTREAM.md for changes.
import Game.Protocol.BtcLean.Script.Bool

/-!
  # Bitcoin Script numbers

  Arithmetic opcodes read stack items as integers. A Script number is stored
  little-endian in sign-magnitude form: the high bit of the final byte is the
  sign and the remaining bits hold the magnitude. The empty string is zero;
  `0x80` alone is negative zero, which also decodes to zero. Padding with
  `0x00` bytes, or moving the sign into an extra `0x80` byte, gives other
  encodings of the same value.

  Each nonzero value has exactly one minimal encoding. Its last byte is
  nonzero in its low seven bits, unless that byte only carries the sign
  because the byte before it already uses its high bit. Opcode operands are
  read with a length limit and, under the relevant script flags, a minimality
  requirement. Bitcoin Core's `CScriptNum` behaviour is the reference. The
  decoder here has no length limit; `read` adds the limit.
-/

namespace BtcLean.Script

namespace ScriptNum

/-! ## Unsigned little-endian bytes -/

/-- The natural number denoted by little-endian bytes: the first byte is the
least significant. -/
def littleEndianValue : List UInt8 → Nat
  | [] => 0
  | byte :: rest => byte.toNat + 256 * littleEndianValue rest

/-- The shortest little-endian bytes of a natural number, with no trailing zero
byte. Zero has the empty encoding. -/
def magnitudeBytes (n : Nat) : List UInt8 :=
  if n = 0 then [] else UInt8.ofNat (n % 256) :: magnitudeBytes (n / 256)
termination_by n
decreasing_by omega
/-! ## Signed Script numbers -/

/-- Decode a Script number: little-endian magnitude, with the high bit of the
last byte as the sign. The empty string is zero. -/
def decode (bytes : List UInt8) : Int :=
  match bytes.reverse with
  | [] => 0
  | last :: higherFirst =>
      let magnitude := littleEndianValue higherFirst.reverse +
        256 ^ higherFirst.length * (last.toNat % 128)
      if 128 ≤ last.toNat then -(magnitude : Int) else magnitude

/-- Encode an integer as its minimal Script number. If the top magnitude byte
already uses its high bit, a separate `0x00` or `0x80` sign byte follows. -/
def encode (n : Int) : List UInt8 :=
  match (magnitudeBytes n.natAbs).reverse with
  | [] => []
  | top :: lowerFirst =>
      if top.toNat < 128 then
        lowerFirst.reverse ++ [if n < 0 then top + 0x80 else top]
      else
        lowerFirst.reverse ++ [top, if n < 0 then 0x80 else 0]

/-- The consensus minimal-encoding test. The empty string is minimal. A
nonempty string is minimal when its last byte has a nonzero low seven bits,
or when there are at least two bytes and the byte before the last has its high
bit set. -/
def IsMinimal (bytes : List UInt8) : Bool :=
  match bytes.reverse with
  | [] => true
  | last :: rest =>
      last.toNat % 128 != 0 ||
        match rest with
        | [] => false
        | previous :: _ => 128 ≤ previous.toNat

/-- Read a Script number operand. Reading fails when the string is longer than
`maxLength`, or when minimality is required and the string is not minimal. -/
def read (requireMinimal : Bool) (maxLength : Nat) (bytes : List UInt8) :
    Option Int :=
  if maxLength < bytes.length then none
  else if requireMinimal && !IsMinimal bytes then none
  else some (decode bytes)

end ScriptNum

end BtcLean.Script
