# primegenerator

非自明約数の個数をエネルギーとする Lean モデルです。素数性の基準は
Mathlib の `Nat.Prime` に統一しています。

## 定義と互換性

| 名前 | 現在の意味 |
|---|---|
| `isPrime n` | `Nat.Prime n` の互換名 |
| `isPrime_iff_no_nontrivial_divisors` | 旧条件 `n > 1 ∧ ∀ m, 1 < m → m < n → n % m ≠ 0` との全自然数での同値性 |
| `generates g n` | `isPrime n`。従来どおり `g` に依存しない仕様上の契約 |
| `generatesImpl g n` | `g.generate n`。生成器の候補と検証の実装を評価 |
| `isStableFixedPoint n` | `n > 1 ∧ interferenceEnergy n = 0` |

既存の定義名・定理名を維持しています。旧 `isPrime` の本体を直接展開していた
証明では、`rw [isPrime_iff_no_nontrivial_divisors n]` を使うと旧条件を取り出せます。
`prime_iff_stable_fixed_point` は同じ命題を証明し続け、`Dynamic` の収束定理も
この互換名を通じて `Nat.Prime` と接続します。

`PG12` / `PG24` の候補フィルターは `2` と `3` を含まず、`PG1224` は両者を
明示的に含みます。`interferenceEnergy_fast` は `Finset` による等価な表現であり、
高速な prime-wave 計算を提供するものではありません。

`FFI.estimatePeriodU64` は、任意の `UInt64` 入力について固定値 `24` を返す
仮実装です。C の `estimate_period` と C# の `EstimatePeriod` も同じ動作です。
データからの周期推定や、素数波動の周期に関する証明は含みません。

## 検証

このディレクトリで次を実行します。

```sh
lake build
lake exe primegenerator
```

`lake build` の既定対象は `primegenerator` と `ReviewTests` です。
[RH3 の回帰証明](ReviewTests/RH3.lean) は旧定義との同値性、素数・合成数、
エネルギーが 0 の `0` / `1`、生成器の `2` / `3` の扱い、固定値の周期 API を検証します。
`sorry` の警告はこのテストモジュールではエラーとして扱います。

```sh
lake build ReviewTests
```

これらは対象の依存モジュールを検証します。未参照の Provider ファイルを含む
全ソースの一括検証ではありません。版は `lean-toolchain` と `lake-manifest.json`
で固定し、実装範囲は [リポジトリ README](../README.md) を参照してください。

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

## C / Lean differential validation

The optional `rh2_reference` executable is built through CMake, separately from
the default `primegenerator` and `ReviewTests` targets. See the
[C / Lean test instructions](../tests/native_lean/README.md) for building the
independent reference, comparing the native API, and checking the negative control.
