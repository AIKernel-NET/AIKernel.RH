import Lean.Elab.Deriving.FromToJson
import ILA.Primegenerator.FFI

open Lean ILA.Primegenerator

namespace RH2

structure Case where
  id : Nat
  operation : String
  inputs : Array Nat
  deriving FromJson, ToJson

structure Row extends Case where
  values : Array Nat
  deriving ToJson

-- Use the existing proposition, with its computational decidability made explicit.
private def stable (n : Nat) : Bool :=
  @decide (isStableFixedPoint n)
    (inferInstanceAs (Decidable (n > 1 ∧ interferenceEnergy n = 0)))

private def bit (value : Bool) : Nat := if value then 1 else 0

private def phaseValues (n : Nat) : Array Nat :=
  let u := UInt64.ofNat n
  #[ (FFI.phaseU8 u).toNat, (FFI.phaseU64 u).toNat,
     (FFI.phaseResidueU64 u).toNat, (FFI.estimatePeriodU64 u).toNat ]

private def bounded (ns : Array Nat) : Except String Unit := do
  if ns.any (· > 10000) then
    throw "energy/prime inputs exceed the reference evaluation bound (10000)"

private def evaluate (c : Case) : Except String Row := do
  if c.inputs.any (· ≥ 2 ^ 64) then throw "input does not fit uint64_t"
  let values ← match c.operation, c.inputs.toList with
    | "scalar", [n] => do
      bounded c.inputs
      let phase := phaseValues n
      -- No *Extern declaration is called. All expected values come from Lean bodies.
      pure <| #[interferenceEnergy n, (FFI.interferenceEnergyFastU64 (UInt64.ofNat n)).toNat,
        bit (stable n), bit (decide (Nat.Prime n))] ++ phase ++ #[n % 12]
    | "phase", [n] => pure (phaseValues n)
    | "difference", [a, b] =>
      pure #[(FFI.phaseDifferenceU64 (UInt64.ofNat a) (UInt64.ofNat b)).toNat]
    | "batch", _ => do
      bounded c.inputs
      pure (c.inputs.map interferenceEnergy)
    | "map", _ => pure (c.inputs.map fun n => (FFI.phaseU8 (UInt64.ofNat n)).toNat)
    | "search", [start, stop, capacity] => do
      if capacity > 512 then throw "search capacity exceeds 512"
      if capacity == 0 || start > stop then pure #[]
      else
        bounded #[start, stop]
        if stop + 1 - start > 512 then throw "search interval exceeds 512 inputs"
        pure <| (((List.range (stop + 1 - start)).map (start + ·)).filter stable).take capacity |>.toArray
    | _, _ => throw s!"unknown operation or invalid arity: {c.operation}"
  pure { toCase := c, values }

end RH2

def main (args : List String) : IO UInt32 := do
  -- Deliberately exercise the rejecting symbol once; normal evaluation below
  -- calls only Lean bodies. The C guard must exit before this print can finish.
  if args == ["--check-native-guard"] then
    -- Keep the argument runtime-dependent so closed-term extraction cannot
    -- hoist this deliberately failing call into module initialization.
    IO.println s!"unexpected native value: {FFI.interferenceEnergyExtern (UInt64.ofNat args.length)}"
    return 2
  let [inputPath, outputPath] := args
    | IO.eprintln "usage: rh2_reference INPUT.json OUTPUT.json"; return 2
  let parsed := (Json.parse (← IO.FS.readFile inputPath)).bind
    (fromJson? (α := Array RH2.Case))
  let cases ← match parsed with
    | .ok cases => pure cases
    | .error message => throw (IO.userError s!"invalid reference request: {message}")
  if cases.isEmpty || cases.size > 4096 then
    IO.eprintln "expected 1..4096 reference cases"
    return 2
  let stdout ← IO.getStdout
  stdout.putStrLn s!"Lean reference evaluating {cases.size} cases."
  stdout.flush
  let mut rows : Array RH2.Row := #[]
  for c in cases do
    match RH2.evaluate c with
    | .ok row => rows := rows.push row
    | .error message => IO.eprintln s!"case {c.id}: {message}"; return 2
    if rows.size % 256 == 0 then
      stdout.putStrLn s!"Lean reference evaluated {rows.size}/{cases.size} cases."
      stdout.flush
  IO.FS.writeFile outputPath <| (Json.mkObj [
    ("schemaVersion", toJson "rh2.reference.v1"), ("rows", toJson rows)]).compress
  IO.println s!"Lean reference evaluated {rows.size} cases."
  return 0
