# primegenerator

## Proof validation

The repository-root workflow `.github/workflows/lean_action_ci.yml` runs on
pushes and pull requests to `dev`, and supports manual dispatch. It uses the
toolchain in `lean-toolchain` and the dependencies pinned in `lake-manifest.json`.

From the repository root (Python 3 and elan/Lake required):

```sh
cd lean
lake build
cd ..
python3 -B -m unittest discover -s scripts/tests -v
python3 -B scripts/check_lean_proofs.py
```

On Windows, use `python` instead of `python3` where appropriate.

The proof guard builds every Git-visible project module under `lean/`, including
files that `Main` does not import. It then re-elaborates each source with Lean,
promotes the `hasSorry` diagnostic to an error, and rejects local axiom
declarations in the resulting environment. Declaration types and bodies are also
checked for `sorryAx`, even when diagnostic-test commands consume the warning.
This covers `sorry`, `admit`, unused
and private axioms, anonymous examples, and macro-generated declarations.
Comments and string literals are not treated as declarations. Foundational
axioms imported from Lean/mathlib and `@[extern] opaque` function declarations
remain supported. Ignored Lake dependencies, build artifacts, and prose samples
are not project source files.

A build, import, elaboration, or proof-guard failure fails the check. There is no
allowlist of failing project files. This is a project-source check, not an
independent audit of mathlib or a proof of the external C implementations.

Validation results, including the follow-up corrections to the Provider imports,
are recorded in
[`REVIEW_RH1-v0.1.3.md`](../docs/operations/REVIEW_RH1-v0.1.3.md).
