import Lean

/- Re-elaborate one source file with Lean's parser and kernel. Check only declarations
   introduced by that file: Lean/mathlib's foundational axioms are not local axioms.
   The hasSorry diagnostic also covers anonymous examples and macro-generated admits. -/
unsafe def main (args : List String) : IO UInt32 := do
  let [moduleName, fileName] := args
    | IO.eprintln "usage: lean --run check_lean_proofs.lean MODULE FILE"; return 2
  Lean.initSearchPath (← Lean.findSysroot)
  Lean.enableInitializersExecution
  let input ← IO.FS.readFile fileName
  let some env ← Lean.Elab.runFrontend input {} fileName moduleName.toName
      (errorOnKinds := #[`hasSorry])
    | return 1
  let axioms : Array Lean.Name := env.checked.get.constants.foldStage2 (fun names name info =>
    match info with
    | .axiomInfo _ => names.push name
    | _ => names) #[]
  -- Diagnostic-test commands can consume warnings. Inspect retained declaration
  -- bodies as well, including private theorems and opaque definitions.
  let admitted : Array Lean.Name := env.checked.get.constants.foldStage2 (fun names name info =>
    if info.type.hasSorry || (info.value? (allowOpaque := true)).any (·.hasSorry) then
      names.push name
    else names) #[]
  for name in axioms.qsort (fun a b => Lean.Name.quickLt a b) do
    IO.eprintln s!"{fileName}: forbidden local axiom: {name}"
  for name in admitted.qsort (fun a b => Lean.Name.quickLt a b) do
    IO.eprintln s!"{fileName}: forbidden admitted declaration: {name}"
  if !axioms.isEmpty || !admitted.isEmpty then return 1
  IO.println s!"Proof guard passed: {fileName}"
  return 0
