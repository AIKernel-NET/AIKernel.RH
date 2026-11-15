import ILA.Primegenerator.Dynamic
import ILA.Primegenerator.FFI

open ILA.Primegenerator ILA.Provider

set_option warningAsError true

-- Preserve the previous public predicates over all naturals, not just samples.
example (n : Nat) :
    isPrime n ↔ n > 1 ∧ ∀ m, 1 < m → m < n → n % m ≠ 0 :=
  isPrime_iff_no_nontrivial_divisors n

example (g : PrimeGenerator) (n : Nat) :
    generates g n ↔ n > 1 ∧ ∀ m, 1 < m → m < n → n % m ≠ 0 :=
  isPrime_iff_no_nontrivial_divisors n

example (n : Nat) : Nat.Prime n ↔ isStableFixedPoint n :=
  prime_iff_stable_fixed_point n

example (n : Nat) : ∃ k, Nat.Prime (Nat.iterate step k n) :=
  iterate_converges_to_prime' n

example : ¬ isPrime 0 := by unfold isPrime; decide
example : ¬ isPrime 1 := by unfold isPrime; decide
example : isPrime 2 ∧ isPrime 3 := by unfold isPrime; decide
example : ¬ isPrime 49 := by unfold isPrime; decide
example : isPrime 97 := by unfold isPrime; decide
example : ¬ isPrime 561 := by norm_num [isPrime]

-- Energy zero alone must not classify 0 or 1 as a prime/stable point.
example : interferenceEnergy 0 = 0 ∧ ¬ isStableFixedPoint 0 := by
  simp [interferenceEnergy, isStableFixedPoint]

example : interferenceEnergy 1 = 0 ∧ ¬ isStableFixedPoint 1 := by
  simp [interferenceEnergy, isStableFixedPoint]

example : generatesImpl PG1224 2 ∧ generatesImpl PG1224 3 := by
  norm_num [generatesImpl, PG1224]

-- Keep the legacy, generator-independent contract distinct from implementation.
example : generates PG12 2 ∧ ¬ generatesImpl PG12 2 := by
  norm_num [generates, isPrime, generatesImpl, PG12,
    isPrimeCandidate12, isResidueCandidate, base12Allowed]

example : generates PG24 3 ∧ ¬ generatesImpl PG24 3 := by
  norm_num [generates, isPrime, generatesImpl, PG24,
    isPrimeCandidate24, isResidueCandidate, base24Allowed]

-- This verifies the documented placeholder over the entire UInt64 domain.
example (n : UInt64) : FFI.estimatePeriodU64 n = 24 := rfl
