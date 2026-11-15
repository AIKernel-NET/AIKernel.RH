# C / Lean differential tests (RH2)

These tests compile and run the current Lean definitions on a deterministic input set, then
call the compiled C shared library with exactly those inputs. The expected
numbers are produced at test time by Lean, not copied into Python or taken from
the checked-in generated C file. Normal reference evaluation calls no `*Extern`
declaration, and the C libraries are loaded only after the Lean child process exits.

## Run

Required: CMake 3.20+, a C11 compiler, Python 3.9+, and elan's `lake` / `leanc` on `PATH`.
The repository's `lean-toolchain` and `lake-manifest.json` select the Lean and
mathlib versions. Run from the repository root:

```sh
cmake -S native/AIKernel_RH -B build/rh2 -DCMAKE_BUILD_TYPE=Release -DAIKERNEL_RH_BUILD_DIFFERENTIAL_TESTS=ON
cmake --build build/rh2 --config Release
ctest --test-dir build/rh2 -C Release --output-on-failure -V
```

Use an x64 developer shell or an x64 Visual Studio generator on Windows.
For an uncached Lean setup, `cd lean` and `lake exe cache get` can fetch the pinned
mathlib build cache before running the tests. The root workflow
`.github/workflows/native_lean_differential.yml` runs on pushes / PRs to `dev`,
with Windows and Ubuntu jobs, and obtains that cache through Lean Action.

The CMake option defaults to `OFF`. Normal native builds retain their existing
dependencies and do not build the faulty test library or require Python/Lean.
The opt-in test loads the current production C source as a shared library; it
does not link the generated Lean C into the production ABI. Lake builds the
separate `rh2_reference` executable from the checked-out Lean sources. That
executable does not link the production C library. CMake builds it before CTest;
CTest never rebuilds or reuses an old JSON result. Its Lake target is opt-in,
separate from the default `primegenerator` and RH3 `ReviewTests` targets.
CTest applies a 30-minute timeout to the entire test and its child processes.
The build and reference evaluation have separate progress messages.

The Lean FFI object also contains unused wrappers for the native C ABI. The
reference links `reference_guard.c` in their place: every such call exits with
code 97 without returning a number. CTest invokes
`--check-native-guard` separately to require that exact rejection before the
normal reference run. CMake compiles this guard with `leanc`, then relinks only
the test executable on every test build so changes to the foreign object cannot
remain cached. Build this optional Lake target through the CMake commands above.

## Reference mapping

| C API | Lean reference |
|---|---|
| `get_interference_energy` | `interferenceEnergy` and `FFI.interferenceEnergyFastU64` |
| `is_prime_phase` | `isStableFixedPoint` and `Nat.Prime` |
| `get_phase` | `FFI.phaseU8` and `FFI.phaseU64` (which use `Phase.ofNat?`) |
| `get_phase_residue` | `FFI.phaseResidueU64` |
| `get_phase_difference` | `FFI.phaseDifferenceU64` |
| `estimate_period` | `FFI.estimatePeriodU64` |
| `get_interference_detail` | Phase and energy above; `n % 12` for the documented detail residue |
| `get_interference_energy_batch` | `interferenceEnergy` for each input, preserving order |
| `map_to_phase` | `FFI.phaseU8` for each input, preserving order |
| `search_stable_points` | Inclusive interval filtered by `isStableFixedPoint`, then truncated to capacity |

The pointer / array operations are adapters around existing Lean scalar
definitions. There is no separate pure Lean detail-record or buffer API. The
detail residue is **modulo 12**, while `get_phase_residue` is **modulo 24**, as
specified in [`ffi-prime-phase-generator.md`](../../docs/ffi-prime-phase-generator.md).
The test preserves that distinction. `estimate_period` currently returns the
constant 24 in both implementations; agreement does not establish that it is a
general period-estimation algorithm. RH3 documents this placeholder in the
[repository README](../../README.md) and the ABI declarations.

## Inputs and checks

- Every integer from 0 through 256, selected primes, composites, prime squares,
  prime powers, and Carmichael numbers; extra values use seed `0x524832`.
- All 24-by-24 residue pairs for phase difference; phase-related APIs also cover
  boundaries around 2^31, 2^32, 2^63 and every value from `UINT64_MAX - 47` through
  `UINT64_MAX`.
- Empty, single-element, repeated, reversed, dense, and seeded batches; output
  canaries and unchanged input buffers check lengths and writes.
- Empty / reversed search intervals, inclusive singleton endpoints, capacities
  0/1/2/512, truncation, and untouched buffer tails. `size_t` is bound as
  `ctypes.c_size_t`, not an assumed integer width.

Energy / primality inputs are bounded at 10,000 because the original Lean energy
definition enumerates `List.range n`. Nonempty searches span at most 512 numbers.
Full-width search endpoints are tested only with zero capacity or a reversed
interval; full-width phase operations need no divisor enumeration. This is
finite regression testing, not a proof of equivalence for every uint64 input.

`build/rh2/rh2-artifacts/inputs.json` and `lean-reference.json` retain the exact
shared inputs and Lean outputs. Missing / reordered / mismatched reference rows,
a Lean error, a missing symbol, a different value, or a buffer mismatch fails
the test. Numerical and buffer differences include the case identifier and
input. No failure baseline is skipped.

`faulty_native.c` builds a test-only library from the same source but returns a
wrong energy for input 4. The same comparison must reject it specifically at
that case; a loader error or an unrelated exception is not counted as success.
This guards against accidentally comparing the C implementation with itself or
silently ignoring a numerical mismatch. The negative library must never be
distributed as the production library.
